"""Additional probes, independent of the approved vector outcomes."""
import ast
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from cli import Driver
import conformance
from host import Host, Sinks
from producer import Producer
from quality import Inventory, finding
from reader import Reader
from seed import CHECKS, PURPOSE, ROLES, SHARE, Library, encode, snapshot
from wire import MAX, parse

ROOT = Path(__file__).resolve().parent


def message(body, at=0, key="k", scope="test"):
    return encode(dict(type="command", scope=scope, key=key, at=at, v="0.4", body=body))


def ask(host, op, at, caller="maker", key=None, now=10, facts=CHECKS, **body):
    data = message(dict(body, op=op), at, key or f"k{at}")
    return host.command(data, caller, now, facts, "released")


def ready(sinks=None):
    host = Host("test", ROLES, sinks=sinks)
    ask(host, "route", 0, lane="interpret")
    ask(host, "grant", 1, turn="a", agent="adviser", audience="seed.b", purpose="Review",
        expires=20, view={"limit": "partial", "entries": []})
    return host


class Boundary(unittest.TestCase):
    def test_lexical_before_version(self):
        for raw in (b'{"v":"0.3","ext":-0}', b'{"v":"0.3","x":{"a":0,"\\u0061":1}}',
                    b'{"v":"0.3","s":"\\udfff"}', b'{"\\ud800":0,"v":"0.3"}',
                    b'{"v":"0.3","num":9007199254740991.1}', b'{"v":"0.3","num":NaN}',
                    b'{"v":"0.3","x":1e-8}', b'\xef\xbb\xbf{}', b'\xf0\x80\x80\x80'):
            self.assertEqual(parse(raw, "snapshot"), ("invalid", None))
        self.assertEqual(parse(b'{"v":"0.3","new":true}', "snapshot"), ("unsupported", None))

    def test_scalar_count_and_closed_shape(self):
        for text, outcome in [("🌱"*512, None), ("🌱"*513, "invalid"), ("e\u0301"*257, "invalid")]:
            data = message(dict(op="admit", turn="t", reply=text))
            self.assertEqual(parse(data, "command")[0], outcome)
        for body in (dict(op="pause", role="maker"), dict(op="release", turn="t\n"),
                     dict(op="route", lane="judge", at=1)):
            self.assertEqual(parse(message(body), "command")[0], "invalid")

    def test_wire_returns_no_private_projection(self):
        host = ready()
        for who, scope in [("stranger", "test"), ("maker", "wrong")]:
            ack = host.command(message(dict(op="pause"), scope=scope), who, 10, CHECKS)
            self.assertEqual(ack, dict(type="result", v="0.4", scope=scope, key="k", rev=0,
                                       effect="none", code="denied"))
            self.assertEqual(parse(encode(ack), "result")[0], None)
        self.assertEqual(host.command(b"{}", "maker", 10, CHECKS), {"status": "invalid"})

    def test_result_shape(self):
        ack = dict(type="result", v="0.4", scope="s", key="k", rev=MAX,
                   effect="released", code="uncertain")
        self.assertEqual(parse(encode(ack), "result")[0], "invalid")
        self.assertIsNone(parse(encode(dict(ack, effect="unknown")), "result")[0])


class Authority(unittest.TestCase):
    def test_missing_or_unavailable_is_not_permission(self):
        host = ready()
        for key in ["clearance", "destination", "audience", "purpose", "nonRetention", "callerVerified"]:
            facts = CHECKS.copy()
            del facts[key]
            reply = ask(host, "release", 2, "mediator", turn="a", facts=facts)
            self.assertEqual(reply["code"], "denied")
        host.sinks.available = False
        self.assertEqual(ask(host, "release", 2, "mediator", turn="a")["code"], "denied")
        self.assertEqual(host.sinks.counts, [0]*4)

    def test_concurrent_retries_deliver_once(self):
        host = ready()
        with ThreadPoolExecutor(max_workers=8) as pool:
            replies = list(pool.map(lambda _: ask(host, "release", 2, "mediator", turn="a"), range(24)))
        self.assertEqual(sum(r["code"] == "duplicate" for r in replies), 23)
        self.assertEqual(host.sinks.counts, [1, 1, 0, 0])
        self.assertEqual(host.active.rev, 3)

    def test_boundary_exception_is_not_safe_to_retry(self):
        class LostAck(Sinks):
            def send(self, payload, outcome):
                self.counts[0] += 1
                raise OSError("simulated lost acknowledgment")
        host = ready(LostAck())
        result = ask(host, "release", 2, "mediator", turn="a")
        self.assertEqual((result["code"], result["effect"]), ("uncertain", "unknown"))
        self.assertEqual(ask(host, "release", 3, "mediator", turn="a")["code"], "state")
        self.assertEqual(host.sinks.counts, [1, 0, 0, 0])

    def test_worker_loss_inside_send_before_disposition(self):
        class WorkerLost(BaseException):
            pass

        class Interrupted(Sinks):
            def send(self, payload, outcome):
                self.counts[0] += 1
                raise WorkerLost()

        host = ready(Interrupted())
        with self.assertRaises(WorkerLost):
            ask(host, "release", 2, "mediator", turn="a")
        self.assertEqual(host.active.intent, (("mediator", "k2"), 2))
        self.assertTrue(host.restart(True))
        self.assertTrue(host.restart(True))
        self.assertEqual(host.active.rev, 3)
        self.assertEqual(host.active.exposure, "unknown")
        self.assertEqual(ask(host, "release", 2, "mediator", turn="a")["code"], "duplicate")
        self.assertEqual(ask(host, "release", 3, "mediator", turn="a")["code"], "state")
        self.assertEqual(host.sinks.counts, [1, 0, 0, 0])

    def test_interrupt_every_send_finalization_line(self):
        class WorkerLost(BaseException):
            pass

        # Find executed lines dynamically across supported Python versions.
        for outcome in ("released", "unknown"):
            visited = set()
            for target in [None, "replay"]:
                for line in ([None] if target is None else sorted(visited)):
                    host = ready()
                    code = host.active.finish_send.__code__

                    def interrupt(frame, event, arg):
                        if frame.f_code == code and event == "line":
                            visited.add(frame.f_lineno)
                            if frame.f_lineno == line:
                                raise WorkerLost()
                        return interrupt

                    previous = sys.gettrace()
                    try:
                        sys.settrace(interrupt)
                        result = host.command(message(dict(op="release", turn="a"), 2),
                                              "mediator", 10, CHECKS, outcome)
                        self.assertIsNone(line)
                        self.assertEqual(result["rev"], 3)
                    except WorkerLost:
                        self.assertTrue(host.restart(True))
                        self.assertTrue(host.restart(True))
                        self.assertEqual(host.active.rev, 3)
                        self.assertIn(host.active.exposure, ("unknown", "released"))
                        self.assertIn(host.active.status(), ("closed", "sent"))
                        self.assertEqual(ask(host, "release", 3, "mediator", key="k", turn="a")["code"],
                                         "duplicate")
                        self.assertEqual(ask(host, "release", 3, "mediator", turn="a")["code"], "state")
                        self.assertEqual(host.sinks.counts[0], 1)
                    finally:
                        sys.settrace(previous)
                self.assertGreater(len(visited), 3)

    def test_unfinished_forget_cannot_disclose_after_recovery(self):
        for restart in (True, False):
            host = ready()
            # Lose the worker after consuming the key, just before retirement.
            with patch.object(host, "_retire", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    ask(host, "forget", 2)
            if restart:
                self.assertFalse(host.restart(True))
            self.assertEqual(ask(host, "forget", 2)["code"], "denied")
            self.assertEqual(ask(host, "release", 3, "mediator", turn="a")["code"], "denied")
            self.assertIsNone(host.active)
            self.assertFalse(host.roles)
            self.assertEqual(host.sinks.counts, [0]*4)
            self.assertEqual(host.open_replacement("alias", True, ROLES), "denied")

    def test_interrupted_objection_fails_closed(self):
        class InterruptedKeys(set):
            def add(self, key):
                raise KeyboardInterrupt()

        for restart in (True, False):
            host = ready()
            host.active.keys = InterruptedKeys(host.active.keys)
            with self.assertRaises(KeyboardInterrupt):
                ask(host, "challenge", 2, level="consent")
            self.assertEqual(len(host.active.holds), 1)
            if restart:
                self.assertFalse(host.restart(True))
            self.assertEqual(ask(host, "challenge", 2, level="consent")["code"], "denied")
            self.assertIsNone(host.active)
            self.assertTrue(host.protected)
            self.assertEqual(host.open_replacement("alias", True, ROLES), "denied")

    def test_rollback_retires_and_preserves_barrier(self):
        host = ready()
        ask(host, "challenge", 2, "volunteer", level="harm", now=15)
        host.restart(True)
        self.assertEqual(ask(host, "pause", 3, now=14)["rev"], 0)
        self.assertIsNone(host.active)
        self.assertEqual(host.open_replacement("different", True, ROLES), "denied")

    def test_precise_original_and_closed_turn_checks(self):
        host = ready()
        ask(host, "pause", 2)
        checks = dict(CHECKS, clearance=False)
        self.assertEqual(ask(host, "release", 3, "mediator", turn="a", facts=checks)["code"], "denied")
        self.assertEqual(ask(host, "release", 3, "mediator", turn="b", facts=checks)["code"], "state")

    def test_conflicting_agent_roles_cannot_decide(self):
        host = Host("test", dict(ROLES, agent=["agent", "owner", "independent-reviewer"]))
        ask(host, "route", 0, lane="judge")
        self.assertEqual(ask(host, "commit", 1, "agent", choice="x", basis="y")["code"], "denied")
        ask(host, "challenge", 1, level="authority")
        self.assertEqual(ask(host, "clear", 2, "agent", basis="y")["code"], "denied")

    def test_forget_removes_working_records_and_blocks_reuse(self):
        host = ready()
        ask(host, "release", 2, "mediator", turn="a")
        ask(host, "admit", 3, "adviser", turn="a", reply="sensitive")
        ask(host, "route", 4, lane="judge")
        ask(host, "commit", 5, choice="local", basis="private")
        self.assertEqual(host.active.decisions[0]["basis"], "private")
        ask(host, "forget", 6)
        self.assertIsNone(host.active)
        self.assertIsNone(host.sinks.pending)
        self.assertEqual(host.sinks.counts, [1, 1, 1, 1])
        self.assertEqual(host.open_replacement("test", True, ROLES), "denied")
        self.assertEqual(host.open_replacement("fresh", None, ROLES), "denied")
        self.assertEqual(host.open_replacement("fresh", True), "denied")
        self.assertEqual(host.open_replacement("fresh", True, {"new": ["participant"]}), "opened")
        self.assertFalse(host.active.keys or host.active.used or host.active.decisions)
        msg = message(dict(op="route", lane="judge"), scope="fresh")
        self.assertEqual(host.command(msg, "maker", 10, CHECKS)["code"], "denied")
        self.assertEqual(host.command(msg, "new", 10, CHECKS)["code"], "ok")

    def test_failed_recovery_with_hold(self):
        host = ready()
        ask(host, "challenge", 2, level="consent")
        self.assertFalse(host.restart(False))
        self.assertEqual(host.open_replacement("alias", True, ROLES), "denied")


class Exchange(unittest.TestCase):
    def setUp(self):
        self.root = snapshot("a", "b", "blue", "open", [])
        self.reader = Reader("b")
        self.producer = Producer()

    def send(self, item, facts=SHARE):
        return self.producer.export(encode(item), item["audience"], item["purpose"], facts)

    def test_producer_has_one_tip_and_cannot_reassign_scope(self):
        self.assertEqual(self.send(self.root)["status"], "exported")
        child = dict(self.root, id="next", parent="first")
        self.assertEqual(self.send(child)["status"], "exported")
        for bad in [dict(child, id="fork"), dict(child, id="next", parent=None),
                    dict(child, id="third", parent="next", purpose="Other"),
                    dict(child, id="third", parent="next", audience="c")]:
            self.assertEqual(self.send(bad), {"status": "withheld"})
        self.assertEqual(self.send(self.root, dict(SHARE, withdrawn=True)), {"status": "withheld"})
        self.assertEqual(self.send(self.root)["status"], "exported")

    def test_permissions_precede_duplicates_and_suspension(self):
        raw = encode(self.root)
        for key in SHARE:
            facts = SHARE.copy()
            del facts[key]
            self.assertEqual(self.reader.receive(raw, PURPOSE, facts), {"status": "withheld"})
            self.assertEqual(self.send(self.root, facts), {"status": "withheld"})
        self.assertFalse(self.reader.lines or self.producer.history)
        self.reader.receive(raw, PURPOSE, SHARE)
        conflict = dict(self.root, view=dict(limit="partial", entries=[
            dict(kind="intuition", origin="human", text="Different")]))
        self.assertEqual(self.reader.receive(encode(conflict), PURPOSE, dict(SHARE, permission=False)),
                         {"status": "withheld"})
        self.assertEqual(self.reader.receive(raw, PURPOSE, SHARE), {"status": "duplicate"})

    def test_read_rechecks_and_copies(self):
        record = self.reader.receive(encode(self.root), PURPOSE, SHARE)
        record["display"]["standing"] = "decided"
        lookup = dict(source="a", scope="blue", id="first")
        for key in SHARE:
            checks = dict(SHARE, **{key: not SHARE[key]})
            self.assertEqual(self.reader.read(lookup, PURPOSE, checks), {"status": "withheld"})
        self.assertEqual(self.reader.read(lookup, "Other", SHARE), {"status": "withheld"})
        self.assertEqual(self.reader.read(lookup, PURPOSE, SHARE)["display"], self.root)

    def test_wrong_recipient_and_forged_power(self):
        wrong = dict(self.root, audience="z")
        self.assertEqual(self.reader.receive(encode(wrong), PURPOSE, SHARE), {"status": "withheld"})
        for item in (dict(self.root, role="owner"), dict(self.root, standing="contested"),
                     dict(self.root, standing="decided"), dict(self.root, view=dict(limit="full", entries=[]))):
            self.assertEqual(self.reader.receive(encode(item), PURPOSE, SHARE), {"status": "invalid"})

    def test_history_does_not_touch_a_live_scope(self):
        driver = Driver()
        driver.host = ready()
        before = deepcopy(vars(driver.host.active))
        for action in ("export", "import", "import"):
            response = driver.step(dict(action=action, wireHex=encode(self.root).hex(), recipient="b",
                                        facts=SHARE, purpose=PURPOSE))
            self.assertEqual(response["operationalEffects"], 0)
        self.assertEqual(before, vars(driver.host.active))
        self.assertEqual(driver.host.sinks.counts, [0]*4)


class Experience(unittest.TestCase):
    def test_quality_observes_request_identity(self):
        stock = Inventory("fiction.new")
        for action, req, count in [("confirm", "a", 3), ("preview", "a", 3), ("cancel", "a", 3),
                                   ("confirm", "a", 3), ("preview", "b", 3), ("confirm", "a", 3),
                                   ("advice", "b", 3), ("confirm", "b", 2), ("confirm", "b", 2)]:
            self.assertEqual(stock.act(action, req), count)
        self.assertEqual(finding(stock.packet, 3, stock.events), "pass")
        stock.events[5]["stock"] = 2
        self.assertEqual(finding(stock.packet, 3, stock.events), "fail")

    def test_missing_or_wrong_evidence(self):
        steps = [{"input": "preview", "stock": 3}]
        for override in ({"rule": "unknown"}, {"observed_variant": "shortcut"}):
            self.assertEqual(finding("p", 3, steps, **override), "indeterminate")
        self.assertEqual(finding("p", 3, [{"input": "preview"}]), "indeterminate")

    def test_question_and_separate_inventory(self):
        lib = Library()
        for action in ("invite", "release", "reply", "shortcut", "question", "release", "reply"):
            s = lib.act(action)
        self.assertIn("too early", s["advice"])
        self.assertIn("FAIL", s["test"])
        self.assertEqual((s["stock"], s["choice"]), (3, "open"))
        self.assertEqual(lib.host.sinks.counts, [2, 2, 2, 0])

    def test_late_reply_cannot_replace_new_turn(self):
        lib = Library()
        for action in ("invite", "release", "redirect", "invite", "release", "late"):
            s = lib.act(action, "cancel")
        self.assertIn("Refused", s["log"][-1])
        self.assertIsNone(s["advice"])
        self.assertIn("cancel", lib.act("reply")["advice"])

    def test_contested_exchange_minimizes_disclosure(self):
        lib = Library()
        for action in ("shortcut", "record", "object", "redirect", "record", "unsafe"):
            s = lib.act(action)
        self.assertEqual((s["choice"], s["holds"], s["history"]), ("open", 1, []))
        rev = s["revision"]
        a, b = lib.act("share")["history"]
        self.assertEqual((a["standing"], b["standing"]), ("contested", "open"))
        self.assertEqual([e["kind"] for e in a["view"]["entries"]], ["dissent"])
        self.assertEqual(lib.host.active.rev, rev)
        self.assertEqual(lib.act("withdraw")["history"], [])

    def test_interactive_cli_keeps_direction_and_rejects_late_advice(self):
        script = "invite\nrelease\nredirect cancel\nlate\nforge\nrecord\nquit\n"
        output = subprocess.check_output([sys.executable, "-B", str(ROOT / "cli.py"), "play"],
                                         input=script, text=True)
        self.assertIn("Try late reply · Refused (state)", output)
        self.assertIn("Try agent decision · Refused (denied)", output)
        self.assertIn("Human decision recorded. Explain how to cancel", output)

    def test_reader_process_checks_each_disclosure(self):
        # Exercise the standalone JSONL boundary without the in-process Driver.
        raw = subprocess.check_output([sys.executable, "-B", str(ROOT / "cli.py"), "exchange"])
        ingest, read = [json.loads(line) for line in raw.splitlines()]
        exported = json.loads(bytes.fromhex(ingest["wireHex"]))
        self.assertEqual(exported["standing"], "decided")
        history = {"status": "historical", "display": exported}
        withheld = {"status": "withheld"}

        def run_reader(recipient, *requests):
            stream = "".join(json.dumps(r) + "\n" for r in requests)
            result = subprocess.check_output([sys.executable, "-B", str(ROOT / "reader.py"), recipient],
                                             input=stream, text=True)
            return [json.loads(line) for line in result.splitlines()]

        self.assertEqual(run_reader("seed.c", ingest, read), [withheld, withheld])
        missing = dict(ingest["facts"])
        del missing["permission"]
        revoked = dict(read["facts"], withdrawn=True)
        command = {"action": "command", "wireHex": message({"op": "route", "lane": "interpret"}).hex()}
        actual = run_reader("seed.b",
                            dict(ingest, facts=missing), read,
                            ingest, command, read,
                            dict(read, purpose="Another project"),
                            dict(ingest, facts=revoked), dict(read, facts=revoked))
        # Exact envelopes exclude extra authority and content on refused calls.
        self.assertEqual(actual, [withheld, withheld, history, {"status": "invalid"}, history,
                                  withheld, withheld, withheld])

    def test_held_invitation_cannot_route(self):
        lib = Library()
        before = lib.act("object")
        after = lib.act("invite")
        self.assertIn("held", after["log"][-1])
        for field in ("revision", "lane", "turn", "holds"):
            self.assertEqual(before[field], after[field])

    def test_guided_copy_matches_runs(self):
        import tour
        self.assertEqual((ROOT / "Bicycle.html").read_bytes(), tour.render().encode())
        for name, (path, _, _, choices) in tour.SCENES.items():
            for target, _ in choices:
                self.assertIn(target, tour.SCENES)
            s = tour.replay(path)
            self.assertEqual(s["stock"], 2 if name == "confirm" else 3)
        self.assertIn("FAIL", tour.replay(tour.SCENES["test"][0])["test"])
        self.assertEqual(tour.replay(tour.SCENES["private"][0])["exposure"], "none")
        self.assertEqual(tour.replay(tour.SCENES["stop"][0])["exposure"], "released")
        self.assertEqual(tour.replay(tour.SCENES["alone"][0])["turn"], None)
        self.assertEqual(tour.replay(tour.SCENES["hold"][0])["holds"], 1)


class Runner(unittest.TestCase):
    def test_negative_zero_response_fails(self):
        child = subprocess.CompletedProcess([], 0, stdout=b'{"rev":-0}')
        with patch.object(subprocess, "run", return_value=child):
            self.assertTrue(conformance.check([], [({"action": "x"}, {"rev": 0})], False))

    def test_only_standard_library_in_runner(self):
        tree = ast.parse((ROOT / "conformance.py").read_text())
        for statement in ast.walk(tree):
            if isinstance(statement, ast.ImportFrom):
                self.assertEqual(statement.module, "pathlib")
            elif isinstance(statement, ast.Import):
                for module in statement.names:
                    self.assertIn(module.name, {"argparse", "hashlib", "json", "subprocess", "sys"})

    def test_wrong_adapter_fails_at_named_step(self):
        command = [sys.executable, "-B", str(ROOT / "conformance.py"), "--trace", "shortcut",
                   "--adapter", sys.executable, "-c", """print('{"finding":"pass"}')"""]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL 0.4 shortcut", result.stdout)
        self.assertIn("step 1", result.stdout)

    def test_exact_comparison(self):
        for output in ('{"rev":true}', '{"rev":1,"rev":1}', '{"rev":1,"extra":0}', '{"rev":1.0}'):
            child = subprocess.CompletedProcess([], 0, stdout=output.encode())
            with patch.object(subprocess, "run", return_value=child):
                self.assertTrue(conformance.check([], [({"action": "x"}, {"rev": 1})], False))


if __name__ == "__main__":
    unittest.main()
