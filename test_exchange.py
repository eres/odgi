"""Fictional community archive. Compare independent endpoints using trusted test pipes."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import conformance
from host import Host
from odgi.exchange import decode, exchange

ROOT = Path(__file__).resolve().parent
ALT = [sys.executable, "-B", str(ROOT / "exchange_driver.py")]
REF = [sys.executable, "-B", str(ROOT / "cli.py"), "driver"]
V = conformance.oracle()
YES = V["exchangeDefaults"]
WHY = "Review anonymous browsing"
ITEM = dict(type="snapshot", v="0.4", source="canal", audience="map", purpose=WHY,
            scope="discovery", id="leaf", parent=None, standing="decided",
            view=dict(limit="partial", entries=[dict(kind="decision", origin="human",
                      text="Open the catalogue 🗺", basis="Browse without signing in.")]))


def raw(value):
    return json.dumps(value).encode()


def run_one(adapter, op, value):
    envelope = dict(action=op, recipient=value["audience"], purpose=WHY, facts=YES,
                    wireHex=raw(value).hex())
    return json.loads(subprocess.check_output(adapter, input=raw(envelope) + b"\n"))


def anonymous(status, page):
    if status is None or page is None:
        return "indeterminate"
    return "pass" if (status, page) == (200, "public catalogue") else "fail"


class Exchange(unittest.TestCase):
    def test_pinned(self):
        for trace in V["exchangeTraces"]:
            steps = list(conformance.exchange_trace(V, trace))
            for adapter in (ALT, REF):
                with self.subTest(case=trace["id"], adapter=adapter):
                    self.assertEqual(conformance.check(adapter, steps, False), [])

    def test_crossing(self):
        reply = dict(ITEM, source="map", audience="canal", scope="answer", standing="open",
                     view=dict(limit="partial", entries=[dict(kind="interpretation", origin="human",
                               text="Keep search public too.", basis="Review of canal/discovery/leaf")]))
        for sender, receiver, value in ((REF, ALT, ITEM), (ALT, REF, reply)):
            sent = run_one(sender, "export", value)
            self.assertEqual(sent, dict(status="exported", operationalEffects=0, display=value))
            got = run_one(receiver, "import", sent["display"])
            self.assertEqual(got, dict(status="historical", operationalEffects=0, display=value))

    def test_archive(self):
        self.assertEqual(anonymous(200, "sign-in wall"), "fail")
        self.assertEqual(anonymous(302, "sign-in wall"), "fail")
        self.assertEqual(anonymous(None, None), "indeterminate")
        host = Host("archive", {"maker": ["owner", "participant"], "map": []})

        def act(who, key, rev, op, **kw):
            data = raw(dict(v="0.4", type="command", scope="archive", key=key, at=rev, body=dict(op=op, **kw)))
            self.assertEqual(decode(data)[0], "invalid")
            return host.command(data, who, 10, V["commandDefaults"])["code"]

        self.assertEqual(act("maker", "a", 0, "challenge", level="harm"), "ok")
        self.assertEqual(anonymous(200, "public catalogue"), "pass")
        before = host.inspect()
        self.assertEqual(run_one(ALT, "import", ITEM)["status"], "historical")
        self.assertEqual(host.inspect(), before)
        self.assertEqual(act("map", "b", 1, "clear", basis="I am reviewer"), "denied")
        self.assertEqual(act("maker", "c", 1, "route", lane="judge"), "ok")
        for who, code in (("map", "denied"), ("maker", "held")):
            self.assertEqual(act(who, "d", 2, "commit", choice="Open", basis="Pass"), code)

    def test_permissions(self):
        store = {}

        def call(data, op="import", who="map", facts=YES, purpose=WHY):
            return exchange(store, op, data if op == "read" else raw(data), who, purpose, facts)

        denied = ("withheld", None)
        self.assertEqual(call(ITEM, who="other"), denied)
        self.assertEqual(call(ITEM, purpose="Other"), denied)
        self.assertEqual(store, {})
        display = call(ITEM)[1]
        display["view"].clear()
        collision = dict(ITEM, standing="open")
        for key in YES:
            facts = {k: v for k, v in YES.items() if k != key}
            self.assertEqual(call(collision, facts=facts), denied)
            self.assertEqual(call(collision, facts=dict(facts, **{key: 1})), denied)
        self.assertEqual(call(ITEM, "read"), ("historical", ITEM))
        for op in ("import", "read", "export"):
            self.assertEqual(call(ITEM, op, facts=dict(YES, withdrawn=True)), denied)
        self.assertEqual(call(collision), ("quarantined", None))
        self.assertEqual(call(ITEM, "read"), denied)

    def test_no_context(self):
        request = dict(action="import", wireHex=raw(ITEM).hex())
        for adapter in (ALT, REF):
            result = json.loads(subprocess.check_output(adapter, input=raw(request)))
            self.assertEqual(result, dict(status="withheld", operationalEffects=0))

    def test_tokens(self):
        for token in ('-0', '1e0', '9007199254740992', '"\\ud800"', '{"v":1,"\\u0076":2}'):
            self.assertEqual(decode(('{"v":"0.3","x":' + token + '}').encode())[0], "invalid")
        for data in (b"\xff", b"\xef\xbb\xbf" + raw(ITEM), raw(ITEM) + b"{}"):
            self.assertEqual(decode(data)[0], "invalid")
        for n, status in ((512, "ok"), (513, "invalid")):
            self.assertEqual(decode(raw(dict(ITEM, purpose="🗺"*n)))[0], status)


if __name__ == "__main__":
    unittest.main()
