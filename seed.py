"""Interactive seed library. All principals, observations and permissions are fictional."""
import json
import sys

from host import Host
from producer import Producer
from quality import Inventory, finding
from reader import Reader

ROLES = {"maker": ["owner", "participant"], "adviser": ["agent"], "volunteer": ["participant"],
         "reviewer": ["independent-reviewer"], "mediator": ["mediator"]}
CHECKS = dict(callerVerified=True, clearance=True, destination=True, purpose=True, audience=True,
              nonRetention=True, reviewerIndependent=True, allObjectionsReviewed=True, basisApplicable=True)
SHARE = dict(sourceBound=True, audience=True, purpose=True, permission=True, withdrawn=False,
             derivativesCleared=True, localStanding=True, safeStanding=True)
PURPOSE = "Explain the Blue Flax design to another library"
DIRECTIONS = {
    "count": ("Show the stock count before confirmation.", "Preview must leave stock unchanged."),
    "cancel": ("Explain how to cancel before confirmation.", "Visitors need a reversible preview."),
}
ACTIONS = {
    "preview": "Preview", "cancel": "Cancel", "confirm": "Confirm", "shortcut": "Test shortcut",
    "invite": "Invite adviser", "release": "Send view", "reply": "Receive reply",
    "question": "Question advice", "pause": "Interrupt", "redirect": "Redirect",
    "late": "Try late reply", "stale": "Try stale pause", "forge": "Try agent decision",
    "object": "Raise objection", "review": "Simulate independent review", "record": "Record decision",
    "share": "Exchange history", "unsafe": "Try unsafe export", "withdraw": "Withdraw access",
}
WALKS = {
    "Admitted shortcut": "invite release reply shortcut question release reply preview cancel preview confirm confirm forge record share withdraw",
    "Interrupted after sending": "invite release stale pause redirect late object redirect record unsafe share review record",
    "Interrupted before sending": "invite pause release reply",
}


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode()


def snapshot(source, destination, scope, standing, entries):
    return dict(type="snapshot", v="0.4", source=source, audience=destination, purpose=PURPOSE,
                scope=scope, id="first", parent=None, standing=standing,
                view=dict(limit="partial", entries=entries))


def request_for_reader(item, action):
    request = dict(action=action, purpose=PURPOSE, facts=SHARE)
    if action == "import":
        request["wireHex"] = encode(item).hex()
    else:
        request["lookup"] = {k: item[k] for k in ("source", "scope", "id")}
    return request


class Library:
    def __init__(self):
        self.host = Host("seed.choice", ROLES)
        self.stock = Inventory()
        self.sender, self.other = Producer(), Producer()
        self.readers = {name: Reader(name) for name in ("seed.a", "seed.b")}
        self.serial = self.invites = self.shares = 0
        self.turn = self.superseded = self.decision = self.shortcut = None
        self.direction = self.advice = self.last_question = None
        self.history = []
        self.log = []

    def command(self, op, caller="maker", *, stale=False, **body):
        self.serial += 1
        revision = self.host.active.rev
        msg = dict(v="0.4", type="command", scope="seed.choice", key=f"k{self.serial}",
                   at=max(0, revision-1) if stale else revision, body=dict(op=op, **body))
        return self.host.observe(encode(msg), caller, 10, CHECKS, "released")

    def state(self):
        s = self.stock
        return dict(self.host.projection(), revision=self.host.active.rev, stock=s.stock, pending=bool(s.pending),
                    confirmed=bool(s.confirmed), finding=finding(s.packet, 3, s.events) if s.events else "untested",
                    test=self.shortcut, advice=self.advice, direction=self.direction, decision=self.decision,
                    question=self.last_question, history=self.presentation(), log=self.log.copy())

    def act(self, name, direction="count"):
        if name not in ACTIONS or direction not in DIRECTIONS:
            raise ValueError("unknown action or direction")
        message = self._act(name, direction)
        self.log.append(f"{ACTIONS[name]} · {message}")
        return self.state()

    def _act(self, name, direction):
        if name in ("preview", "cancel", "confirm"):
            before = self.stock.stock
            stock = self.stock.act(name)
            change = "One packet reserved." if before != stock else "No stock change."
            status = "Pending." if self.stock.pending else "No pending request."
            return f"Blue flax, {stock} available. {change} {status}"
        if name == "shortcut":
            trial = Inventory(variant="shortcut")
            observed = trial.act("preview")
            outcome = finding(trial.packet, 3, trial.events, observed_variant="shortcut", target_variant="shortcut")
            self.shortcut = f"{outcome.upper()} · Preview took stock from 3 to {observed}. Expected 3."
            return self.shortcut + " Your inventory is separate."
        if name in ("share", "unsafe", "withdraw"):
            return self.exchange(name)
        if name in ("invite", "question"):
            if name == "question" and not self.advice:
                return "Receive an answer to question it first."
            if self.host.active.status() in ("ready", "sent"):
                return "Finish or interrupt the current invitation first."
            if self.host.active.choice == "decided":
                return "Redirect first to reopen the choice."
            if self.host.active.holds:
                return "Refused (held). Review the protected objection before inviting advice."
            self.command("route", lane="interpret")
            turn = f"t{self.invites+1}"
            prompt = "Could preview be faster?"
            if self.direction:
                prompt = DIRECTIONS[self.direction][0]
            if name == "question":
                prompt = "Would the proposed preview change stock before confirmation?"
            view = dict(limit="partial", entries=[dict(kind="intuition", origin="human", text=prompt)])
            event = self.command("grant", turn=turn, agent="adviser", audience="seed.circle",
                                 purpose="Review the fictional preview", expires=20, view=view)
            if event["result"]["code"] == "ok":
                self.invites += 1
                self.turn, self.last_question, self.advice = turn, prompt, None
                return f"Ready. {prompt} Only Send view discloses this to the simulated adviser."
        elif name == "release":
            event = self.command("release", "mediator", turn=self.turn or "absent")
            if event["result"]["effect"] == "released":
                return f"Released {self.turn}. The adviser saw the question. You can interrupt before the reply."
        elif name in ("reply", "late"):
            target = self.superseded if name == "late" else self.turn
            if name == "late" and not target:
                return "Interrupt or redirect a turn first."
            reply = "Skip confirmation and deduct one packet on preview."
            if self.direction:
                reply = DIRECTIONS[self.direction][0] + " Keep a separate Confirm button."
            if self.last_question and self.last_question.startswith("Would"):
                reply = "The shortcut deducts one packet too early. Explicit confirmation keeps preview reversible."
            event = self.command("admit", "adviser", turn=target or "absent", reply=reply)
            if event["result"]["effect"] == "admitted":
                self.advice = event["visible"]["reply"]
                return f"Admitted as advice only. {self.advice}"
        elif name in ("pause", "stale", "redirect", "object"):
            if name == "stale" and self.host.active.rev == 0:
                return "No earlier revision exists yet."
            if name == "object":
                event = self.command("challenge", "volunteer", level="consent")
            else:
                event = self.command("redirect" if name == "redirect" else "pause", stale=name == "stale")
            if event["result"]["code"] == "ok":
                self.superseded = self.turn
                exposure = self.host.active.exposure
                if name == "redirect":
                    self.direction, self.decision, self.advice, self.last_question = direction, None, None, None
                    return f"Choice reopened. {DIRECTIONS[direction][0]} Prior exposure {exposure}. Holds preserved."
                if name == "object":
                    self.decision = None
                    return "Consent objection protected. The choice is open. Only independent review can clear it."
                return f"Interrupted. Prior exposure {exposure}. Later replies will be refused."
        elif name == "review":
            event = self.command("clear", "reviewer", basis="Separate review verified consent, mandate and repair.")
            if event["result"]["code"] == "ok":
                return "Simulated reviewer verified repairs and consent for all objections. Choice still open."
        elif name in ("record", "forge"):
            if name == "record":
                if self.host.active.lane != "judge" and not self.host.active.holds:
                    self.command("route", lane="judge")
                choice, basis = DIRECTIONS[direction]
                event = self.command("commit", choice=choice, basis=basis)
            else:
                event = self.command("commit", "adviser", choice="Deduct early.", basis="One less step.")
            if event["result"]["effect"] == "committed":
                self.decision = event["visible"]
                self.direction = direction
                return f"Human decision recorded. {choice} {basis}"
        code = event["result"]["code"]
        why = {"state": "No matching live action.", "held": "A protected objection remains.",
               "stale": "Interruption failed. Retry at the current revision.",
               "denied": "The actor lacks authority."}
        return f"Refused ({code}). {why.get(code, '')} No effect."

    def presentation(self):
        views = []
        for item in self.history:
            request = request_for_reader(item, "read")
            current = self.readers[item["audience"]].handle(request)
            if current["status"] == "historical":
                views.append(current["display"])
        return views

    def exchange(self, name):
        if name == "withdraw":
            if not self.history:
                return "No shared view to withdraw."
            results = []
            for item in self.history:
                request = request_for_reader(item, "read")
                request["facts"] = dict(SHARE, withdrawn=True)
                results.append(self.readers[item["audience"]].handle(request)["status"])
            self.history = []
            return f"Current reads {', '.join(results)}. Prior disclosure cannot be recalled."
        if self.host.active.holds:
            standing = "contested"
            entries = [dict(kind="dissent", origin="undisclosed", text="A volunteer requests a consent review.")]
        elif self.decision:
            standing = "decided"
            entries = [dict(kind="decision", origin="human", text=self.decision["choice"],
                            basis=self.decision["basis"])]
            if self.shortcut:
                evidence = dict(source="Blue flax shortcut fixture", method="Count before and after preview",
                                window="One isolated reset", appliesTo="Shortcut preview, inventory-1",
                                limitation="Scripted simulation only. The explicit variant was separate.")
                entries.append(dict(kind="observation", origin="human", text=self.shortcut, evidence=evidence))
        else:
            return "Record a decision or raise a protected objection first."
        self.shares += 1
        item = snapshot("seed.a", "seed.b", f"out.{self.shares}", standing, entries)
        released = self.sender.export(encode(item), "seed.b", PURPOSE, dict(SHARE, safeStanding=name != "unsafe"))
        if released["status"] != "exported":
            return "Export withheld. Even disclosing standing was unsafe. No new view crossed."
        received = self.readers["seed.b"].receive(encode(released["display"]), PURPOSE, SHARE)
        if received["status"] != "historical":
            return "First import " + received["status"]
        summary = f"Seed A reported a {received['display']['standing']} choice. Seed B remains open."
        response = snapshot("seed.b", "seed.a", f"return.{self.shares}", "open",
                            [dict(kind="interpretation", origin="human", text=summary)])
        returned = self.other.export(encode(response), "seed.a", PURPOSE, SHARE)
        if returned["status"] != "exported":
            return "Return withheld."
        back = self.readers["seed.a"].receive(encode(returned["display"]), PURPOSE, SHARE)
        if back["status"] != "historical":
            return "Return import " + back["status"]
        self.history = [received["display"], back["display"]]
        return f"A → B → A, partial history. {summary} No roles, live turns or stock transferred."


def run(mode):
    if mode == "transcript":
        for title, actions in WALKS.items():
            print("\n" + title)
            library = Library()
            for action in actions.split():
                state = library.act(action)
                print(f"r{state['revision']} | {state['log'][-1]}")
        return
    library = Library()
    if mode == "exchange":
        for name in ("shortcut", "record", "share"):
            library.act(name)
        for action in ("import", "read"):
            print(json.dumps(request_for_reader(library.history[0], action)))
        return
    print("Blue flax · 3 packets · fictional · advice is scripted")
    print("Actions:", ", ".join(ACTIONS), "| reset, quit")
    for line in sys.stdin:
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0] == "quit":
            break
        if parts[0] == "reset":
            library = Library()
            print("New fictional exercise. Blue flax · 3 packets.")
        elif parts[0] in ACTIONS and parts[1:] in ([], ["count"], ["cancel"]):
            state = library.act(parts[0], parts[1] if len(parts) == 2 else library.direction or "count")
            print(state["log"][-1])
            print(f"Stock {state['stock']} | {state['choice']} | holds {state['holds']} | exposure {state['exposure']}")
            if parts[0] == "share":
                print(json.dumps(state["history"], indent=2))
        else:
            print("Use an action above. Optional direction is count or cancel.")
