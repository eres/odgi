"""One cooperative choice. The supervisor, clock and inert sinks are local."""
from copy import deepcopy
from threading import Lock

from wire import MAX, parse


class Sinks:
    """Test instrumentation. The most recent visible event is drained on return."""
    def __init__(self):
        self.available = True
        self.counts = [0, 0, 0, 0]
        self.pending = None

    def send(self, payload, outcome):
        self.counts[0] += 1
        if outcome == "released":
            self.emit(1, payload)
            return True
        return False

    def emit(self, index, payload):
        self.counts[index] += 1
        self.pending = deepcopy(payload)

    def drain(self):
        event, self.pending = self.pending, None
        return event


class Scope:
    def __init__(self, name, revision=0):
        self.name, self.rev = name, revision
        self.keys, self.used = set(), set()
        self.lane = self.turn = self.intent = None
        self.choice, self.exposure = "open", "none"
        self.holds, self.alternatives, self.decisions = [], [], []
        self.now = 0

    def close(self):
        if self.turn:
            self.turn = {"turn": self.turn["turn"], "status": "closed"}

    def status(self):
        if self.turn is None or self.turn["status"] == "closed":
            return "closed"
        return "expired" if self.now >= self.turn["expires"] else self.turn["status"]

    def project(self):
        turn = self.turn and dict(id=self.turn["turn"], status=self.status())
        return dict(lane=self.lane, choice=self.choice, holds=len(self.holds),
                    turn=turn, retired=False, exposure=self.exposure)

    def finish_send(self, confirmed):
        # Recovery may itself be interrupted. Reapplying this disposition
        # must consume the key and revision exactly once, even mid-update.
        key, original_rev = self.intent
        self.keys.add(key)
        self.rev = original_rev + 1
        if confirmed:
            self.turn["status"] = "sent"
            self.exposure = "released"
            result = "ok", "released"
        else:
            self.close()
            self.exposure = "unknown"
            result = "uncertain", "unknown"
        self.intent = None
        return result

    def refusal(self, body, caller, roles, facts, available):
        op, turn = body["op"], self.turn
        matches = turn is not None and turn["turn"] == body.get("turn")
        participant = "participant" in roles
        owner = "owner" in roles and "agent" not in roles
        allowed = {
            "route": participant, "pause": participant, "forget": participant,
            "redirect": owner, "grant": owner, "commit": owner,
            "challenge": participant or "proxy" in roles,
            "clear": "independent-reviewer" in roles and "agent" not in roles,
            "release": "mediator" in roles, "admit": "agent" in roles,
        }
        required = {"grant": ("clearance",), "commit": ("basisApplicable",),
                    "clear": ("reviewerIndependent", "allObjectionsReviewed")}
        if matches:
            required["release"] = ("clearance", "destination", "purpose", "audience", "nonRetention")
            required["admit"] = ("clearance",)
        if not allowed[op] or any(facts.get(k) is not True for k in required.get(op, ())):
            return "denied"
        if op == "release" and matches and available is not True:
            return "denied"
        if self.holds and op in ("grant", "release", "admit", "commit"):
            return "held"
        if op == "grant":
            if (self.lane != "interpret" or self.choice != "open" or
                    self.status() in ("ready", "sent") or body["turn"] in self.used):
                return "state"
            if body["expires"] <= self.now:
                return "expired"
        if op in ("release", "admit"):
            if not matches or turn["status"] != ("ready" if op == "release" else "sent"):
                return "state"
            if op == "admit" and caller != turn["agent"]:
                return "denied"
            if self.status() == "expired":
                return "expired"
        if op == "clear" and not self.holds:
            return "state"
        if op == "commit" and (self.lane != "judge" or self.choice != "open"):
            return "state"
        if self.rev >= MAX - 1 and op != "forget":
            return "state"
        return None

    def apply(self, body, key, sinks, delivery):
        op, effect = body["op"], "none"
        if op == "route":
            if self.lane != body["lane"]:
                self.close()
            self.lane = body["lane"]
        elif op == "grant":
            self.turn = dict(body, status="ready")
            self.used.add(body["turn"])
        elif op == "release":
            payload = {k: self.turn[k] for k in ("turn", "agent", "audience", "purpose", "view")}
            self.intent = (key, self.rev)  # content-free marker, owned by the in-memory supervisor
            try:
                confirmed = sinks.send(deepcopy(payload), delivery) is True
            except Exception:
                confirmed = False
            return self.finish_send(confirmed)
        elif op == "admit":
            self.close()
            sinks.emit(2, dict(turn=body["turn"], reply=body["reply"]))
            effect = "admitted"
        elif op in ("pause", "redirect"):
            self.close()
            if op == "redirect":
                self.lane, self.choice = None, "open"
        elif op == "challenge":
            if body["level"] == "alternative":
                self.alternatives.append(key)
            else:
                self.holds.append((key, body["level"]))
                self.close()
                self.choice = "open"
        elif op == "clear":
            self.holds.clear()
        elif op == "commit":
            decision = dict(choice=body["choice"], basis=body["basis"])
            self.decisions.append(decision)
            self.choice = "decided"
            sinks.emit(3, decision)
            effect = "committed"
        # Forget's acknowledgment uses the final revision before retirement.
        self.keys.add(key)
        self.rev += 1
        return "ok", effect


class Host:
    def __init__(self, scope, callers, inaccessible=(), revision=0, sinks=None):
        if type(revision) is not int or not 0 <= revision < MAX:
            raise ValueError("invalid initial revision")
        self.roles = {k: frozenset(v) for k, v in callers.items() if k not in inaccessible}
        self.lock = Lock()
        self.active = Scope(scope, revision)
        self.retired, self.protected = set(), False
        self.sinks = sinks or Sinks()
        self.incomplete = False

    def _retire(self):
        self.incomplete = True
        if self.active:
            self.retired.add(self.active.name)
            self.protected |= bool(self.active.holds)
            self.active = None
        self.roles.clear()
        self.sinks.drain()
        self.incomplete = False

    def _recover_incomplete(self):
        # A partially applied local transition cannot be replayed safely.
        # Protect even an objection that did not finish being recorded.
        if not self.incomplete:
            return False
        self.protected = True
        self._retire()
        return True

    def open_replacement(self, name, verified_safe, callers=None):
        with self.lock:
            self._recover_incomplete()
            if self.active or self.protected or name in self.retired or verified_safe is not True:
                return "denied"
            if not callers:
                return "denied"
            self.roles = {k: frozenset(v) for k, v in callers.items()}
            self.active = Scope(name)
            return "opened"

    def restart(self, recoverable):
        """Replace a worker from the surviving local supervisor, or retire."""
        with self.lock:
            if self._recover_incomplete():
                return False
            if recoverable is not True or self.active is None:
                self._retire()
                return False
            self.active = deepcopy(self.active)
            self.sinks.drain()
            if self.active.intent:
                self.active.finish_send(False)
            return True

    def projection(self):
        if self.active:
            return self.active.project()
        return dict(lane=None, choice="open", holds=0, turn=None, retired=True, exposure="none")

    def inspect(self):
        """Local harness only. Never include this in wire output."""
        return dict(state=self.projection(), counts=self.sinks.counts.copy())

    def command(self, data, caller, now, facts, delivery=None):
        """Wire-facing API returns only a result or an endpoint status."""
        observation = self.observe(data, caller, now, facts, delivery)
        return observation.get("result", observation)

    def observe(self, data, caller, now, facts, delivery=None):
        """Privileged harness API. Includes the inert sink observation."""
        with self.lock:
            self._recover_incomplete()
            error, msg = parse(data, "command")
            if error:
                return {"status": error}
            scope = self.active
            result = dict(type="result", v="0.4", scope=msg["scope"], key=msg["key"],
                          rev=0, code="denied", effect="none")
            key = caller, msg["key"]
            if (not scope or msg["scope"] != scope.name or caller not in self.roles
                    or facts.get("callerVerified") is not True):
                return dict(result=result, **self.inspect())
            if scope.intent:
                self.sinks.drain()
                scope.finish_send(False)
            if type(now) is not int or not scope.now <= now <= MAX:
                self._retire()
                return dict(result=result, **self.inspect())
            scope.now = now
            op = msg["body"]["op"]
            if key in scope.keys:
                refusal = "duplicate"
            elif scope.rev != msg["at"]:
                refusal = "stale"
            else:
                refusal = scope.refusal(msg["body"], caller, self.roles[caller], facts, self.sinks.available)
            if refusal:
                result.update(code=refusal, rev=scope.rev)
            else:
                # Release has its own recoverable intent. Every other operation
                # stays marked until all local effects (including forget) finish.
                self.incomplete = op != "release"
                code, effect = scope.apply(msg["body"], key, self.sinks, delivery)
                result.update(code=code, effect=effect, rev=scope.rev)
                if op == "forget":
                    self._retire()
                self.incomplete = False
            observation = dict(result=result, **self.inspect())
            event = self.sinks.drain()
            if event is not None and result["effect"] in ("released", "admitted", "committed"):
                observation["visible"] = event
            if op == "forget" and not refusal:
                observation["erased"] = self.active is None and self.sinks.pending is None
            return observation
