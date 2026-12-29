"""Fictional projects exercise the same tool boundary over CLI and MCP stdio."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from odgi.agents import Service, Stdio
from odgi.memory import Memory
from odgi.store import Refusal, encode


class Agents(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = self.root / "profile.json"
        self.db = self.root / "index.sqlite"
        self.source = self.root / "case.md"
        self.source.write_text("Explore a quiet gallery.")
        with Memory(self.db) as memory:
            memory.sync("gallery", [self.source])
            self.row = memory.search("gallery")[0]
            self.source.write_text("Secret from a separate project.")
            memory.sync("other", [self.source])
        self.ref = {k: self.row[k] for k in ("id", "revision")}
        self.draft = dict(question="Which door?", rationale="Reduce noise.", references=[self.ref],
                          proposal="Compare two routes.")
        self.service = self.configure()

    def configure(self, *permissions):
        config = dict(active="gallery", products={"gallery": str(self.db)})
        if permissions:
            config.update(permissions=list(permissions))
        self.config.write_bytes(encode(config))
        self.config.chmod(0o600)
        return Service(self.config)

    def test_resume_without_a_model(self):
        from odgi.intelligence import Studio
        service = self.configure("read", "propose")
        active = service.call("context", {})["result"]["active"]
        rows = service.call("search", {"query": "quiet"})["result"]
        view = Studio().prepare(active, self.draft["question"], rows)
        self.assertEqual(view["decision"], "pending")
        self.assertEqual(view["facts"][0]["revision"], self.ref["revision"])
        self.assertFalse(any(view["untrusted_analysis"].values()))
        draft = service.call("propose_evaluation", self.draft)["result"]
        restored = Service(self.config).call("sessions", {})["result"]
        self.assertEqual(restored, [draft])
        path, = self.root.glob("sessions-*/*.json")
        path.write_bytes(encode(dict(draft, product="other")))
        with self.assertRaises(Refusal):
            service.call("sessions", {})

    def test_query_contract(self):
        schema = self.service.tools["search"]["inputSchema"]
        self.assertEqual(schema["properties"]["query"]["maxLength"], 1024)
        for query in ("x" * 1025, "word " * 65):
            with self.assertRaises(Refusal):
                self.service.call("search", dict(query=query))

    def test_no_implicit_access(self):
        self.assertEqual(self.service.call("products", {})["result"], ["gallery"])
        self.assertEqual(self.service.call("evidence", dict(id=self.row["id"]))["result"], [self.row])
        for tool, args in [("search", dict(product="other")), ("search", dict(path="/tmp")),
                           ("propose_evaluation", self.draft), ("approve", {}), ("observe", {})]:
            with self.assertRaises(Refusal):
                self.service.call(tool, args)
        self.assertFalse(list(self.root.glob("sessions-*")))
        self.config.chmod(0o644)
        with self.assertRaises(Refusal):
            self.service.call("context", {})

    def test_scoped_recovery(self):
        service = self.configure("read", "propose")
        self.assertNotIn("observe", service.tools)
        before = self.db.read_bytes()
        saved = service.call("propose_evaluation", self.draft)["result"]
        self.assertEqual(saved["status"], "pending")
        self.assertEqual(Service(self.config).call("sessions", dict(id=saved["id"]))["result"], [saved])
        self.assertEqual(before, self.db.read_bytes())
        self.assertEqual(service.call("sessions", {"id": "../../profile"})["result"], [])
        observer = self.configure("read", "observe")
        self.assertNotIn("propose_change", observer.tools)
        with self.assertRaises(Refusal):
            service.call("propose_change", self.draft)
        observer.call("observe", dict(question="Door?", rationale="Sound test.", references=[self.ref],
                                      observed="Louder near the door."))

    def test_learning(self):
        service = self.configure("read", "propose")
        lesson = dict(question="Door?", rationale="Sound.", references=[self.ref], lesson="Offer a map.",
                      applies="Galleries", limits="One door", counterevidence="Unknown", next_test="Try two.")
        service.call("propose_learning", lesson)
        with self.assertRaises(Refusal):
            service.call("propose_learning", dict(lesson, next_test=""))
        with Memory(self.db) as memory:
            memory.sync("gallery", [dict(path=self.source, layer="principles")])
            self.ref.update(revision=memory.search("gallery")[0]["revision"])
        with self.assertRaises(Refusal):
            service.call("propose_learning", lesson)
        with self.assertRaises(Refusal):
            service.call("propose_change", dict(self.draft, references=[dict(self.ref, revision="old")]))

    def test_stdio_and_cli(self):
        command = [sys.executable, "-B", "-m", "odgi.agents", str(self.config)]
        args = dict(query="quiet")
        cli = subprocess.run(command + ["call", "search"], input=encode(args), capture_output=True, check=True)
        messages = [
            dict(id=1, method="initialize", params=dict(protocolVersion="2025-11-25", capabilities={},
                                                       clientInfo=dict(name="local", version="1"))),
            dict(method="notifications/initialized"),
            dict(id=2, method="tools/list"),
            dict(id=3, method="tools/call", params=dict(name="search", arguments=args)),
            dict(id=4, method="tools/call", params=dict(name="search", arguments=dict(product="other"))),
        ]
        wire = b"".join(encode(dict(msg, jsonrpc="2.0")) + b"\n" for msg in messages)
        out = subprocess.run(command + ["stdio"], input=wire, capture_output=True, check=True).stdout
        init, listing, call, refused = map(json.loads, out.splitlines())
        self.assertEqual(init["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(listing["result"]["tools"], list(self.service.tools.values()))
        self.assertTrue(refused["result"]["isError"])
        self.assertNotIn(b"Secret", out)
        self.assertEqual(call["result"]["structuredContent"], json.loads(cli.stdout))
        self.assertEqual(json.loads(cli.stdout)["result"], [self.row])

    def test_report_partial_results(self):
        with Memory(self.db) as memory:
            memory.sync("gallery", [dict(path=self.source, id=str(i), layer="principles") for i in range(51)])
        reply = self.service.call("criteria", {})
        self.assertTrue(reply["truncated"])
        self.assertEqual(len(reply["result"]), 50)

    def test_stateless(self):
        server = Stdio(self.service)
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientCapabilities": {}}
        params = dict(_meta=meta)
        msg = dict(jsonrpc="2.0", method="server/discover", id=1, params=params)
        self.assertEqual(server.respond(encode(msg))["result"]["supportedVersions"], ["2026-07-28"])
        for method in ("server/discover", "tools/list"):
            result = server.respond(encode(dict(msg, method=method)))["result"]
            self.assertEqual((result["ttlMs"], result["cacheScope"]), (0, "private"))
        msg.update(method="tools/call", id=2)
        params.update(name="context")
        result = server.respond(encode(msg))["result"]
        self.assertEqual(result["resultType"], "complete")
        self.assertEqual(result["structuredContent"], self.service.call("context", {}))
        meta["io.modelcontextprotocol/protocolVersion"] = "unknown"
        self.assertEqual(server.respond(encode(msg))["error"]["code"], -32022)
        del params["_meta"]
        self.assertIn("error", server.respond(encode(msg)))

    def test_notification_cannot_write(self):
        service = self.configure("read", "propose")
        server = Stdio(service)
        msg = dict(jsonrpc="2.0", method="tools/call", params=dict(name="prepare_review", arguments=self.draft))
        self.assertIn("error", server.respond(encode(dict(msg, id=1))))
        server.respond(encode(dict(jsonrpc="2.0", id=2, method="initialize", params=dict(protocolVersion="2025-06-18"))))
        server.respond(encode(dict(jsonrpc="2.0", method="notifications/initialized")))
        self.assertIsNone(server.respond(encode(msg)))
        self.assertIn("error", server.respond(encode(dict(msg, id=None))))
        self.assertIn("error", server.respond(b'{"id":2,"id":3}'))
        self.assertEqual(service.call("sessions", {})["result"], [])


if __name__ == "__main__":
    unittest.main()
