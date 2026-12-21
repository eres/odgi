"""Black-box checks of the installed session. All human actions are fictional."""
import http.client
import json
import os
from http.server import ThreadingHTTPServer
from threading import Event, Thread

from test_advice import Endpoint, OLLAMA
import subprocess
import unittest
from urllib.parse import urlsplit

from test_project import Installed


class Session(Installed):
    def start(self):
        proc = subprocess.Popen([self.app, "ui", "--no-open"], cwd=self.cwd, env=self.env,
                                stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait, 5)
        self.addCleanup(proc.terminate)
        proc.stdout.readline()
        url = urlsplit(proc.stdout.readline().strip())
        self.assertEqual(url.hostname, "127.0.0.1")
        self.url = url
        self.headers = {"Origin": "http://" + url.netloc, "X-Session": url.fragment,
                        "Content-Type": "application/json"}
        return proc

    def request(self, action=None, status=200, headers=None, endpoint="/api", **fields):
        c = http.client.HTTPConnection(self.url.netloc, timeout=4)
        try:
            c.request("POST" if action else "GET", endpoint,
                      json.dumps(dict(action=action, **fields)) if action else None,
                      {**self.headers, **(headers or {})})
            reply = c.getresponse()
            raw = reply.read()
            self.assertEqual(reply.status, status, raw)
            self.assertEqual(reply.getheader("Cache-Control"), "no-store")
            return json.loads(raw) if action else raw
        finally:
            c.close()

    def test_boundary(self):
        self.start()
        self.assertIn(b"Governance Initiative", self.request(endpoint="/"))
        self.assertIn(b"sessionStorage", self.request(endpoint="/app.js"))
        self.request(endpoint="/.odgi/project.json", status=403)
        for h in ({"Host": "localhost"}, {"Origin": "null"}, {"X-Session": ""},
                  {"Content-Type": "text/plain"}, {"Origin": "https://example.invalid"}):
            self.request("state", headers=h, status=403)
        self.assertEqual(list(self.cwd.iterdir()), [])
        for action in ("commit", "resolve", "renew", "send", "release", "withdraw", "import", "read"):
            self.assertIn("confirmation", self.request(action, ack="false", status=409)["error"])

    def test_setup_edit(self):
        self.start()
        plan = dict(name="type", paths="Practice.md", templates=True, purpose="Lettering")
        original = self.cwd / "Practice.md"
        original.write_text("Keep this rule")
        proof = self.request("plan", **plan)["proof"]
        self.assertEqual(list(self.cwd.iterdir()), [original])
        self.request("apply", **dict(plan, purpose="Other"), proof=proof, ack=True, status=409)
        self.request("apply", **plan, proof=proof, ack=True)
        view = self.request("state")
        self.assertEqual(view["purpose"], "Lettering")
        self.assertEqual(original.read_text(), "Keep this rule")
        opened = self.request("open", path="Practice.md")
        for op in ("save", "create"):
            self.request(op, path="Practice.md" if op == "save" else "Big.md",
                         hash=opened["hash"], ack=True, text="x"*265000, status=409)
        self.assertFalse((self.cwd / "Big.md").exists())
        self.assertEqual(original.read_text(), "Keep this rule")
        original.write_bytes(b"\n# Keep\r\n")
        original.chmod(0o644)
        self.request("save", path=original.name, hash=self.request("open", path=original.name)["hash"],
                     text="\n# Keep\n", ack=True)
        self.assertEqual(original.read_bytes(), b"\n# Keep\r\n")
        self.assertEqual(original.stat().st_mode & 0o777, 0o644)
        original.write_text("An external edit")
        self.request("save", path="Practice.md", hash=opened["hash"], ack=True, text="replace", status=409)
        self.assertEqual(original.read_text(), "An external edit")
        self.request("create", path="Guide.md", text="Another rule")
        self.assertIn("Guide.md", self.result("status")["documents"])
        os.link(original, self.cwd / "Link.md")
        (self.cwd / "Alias.md").symlink_to(original)
        for path in ("../escape.md", "Link.md", "Alias.md", ".git/config.md", "config.py"):
            self.request("map", path=path, status=409)

    def test_cancel_waiting_cli(self):
        self.setup_choice()
        self.start()
        with ThreadingHTTPServer(("127.0.0.1", 0), Endpoint) as peer:
            peer.arrived, peer.resume, peer.seen = Event(), Event(), []
            peer.code, peer.body = 200, OLLAMA
            Thread(target=peer.serve_forever, args=(0.05,), daemon=True).start()
            try:
                self.call("adviser", "configure", "ollama", "--url",
                          f"http://127.0.0.1:{peer.server_port}/api/generate", "--model", "paper")
                self.request("prepare", id="door", question="Test", status=409)
                view = self.result("advise", "prepare", "door", "Test")
                with subprocess.Popen([self.app, "advise", "send", "door", "Test", "--authorize",
                                       view["authorize"], "--non-retaining"], cwd=self.cwd,
                                      env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
                    self.assertTrue(peer.arrived.wait(4))
                    self.assertEqual(self.request("cancel")["last_exposure"], "possible")
                    peer.resume.set()
                    self.assertEqual(proc.communicate(timeout=5)[0], b"")
                    self.assertEqual(proc.returncode, 3)
                self.assertEqual(len(peer.seen), 1)
                self.assertEqual(self.request("state")["decisions"][0]["standing"], "open")
            finally:
                peer.resume.set()
                peer.shutdown()

    def test_roundtrip(self):
        self.setup_choice()
        p = self.start()
        self.request("add", id="grid", principle="Our rule.md", choice="Use a grid", reason="Line up")
        self.assertIn("grid", self.result("status")["decisions"])
        self.call("decision", "challenge", "door", "Question consent")
        p.terminate()
        p.wait(4)
        old = self.headers["X-Session"]
        self.start()
        self.request("state", headers={"X-Session": old}, status=403)
        d = self.request("state")["decisions"][0]
        self.assertEqual(d["holds"], ["Question consent"])
        self.request("commit", id="door", at=d["revision"], ack=True, status=409)
        self.commit(3)
        self.request("resolve", id="door", disposition="Fictional review", at=d["revision"], ack=True)
        self.request("commit", id="door", at=self.revision(), ack=True)
        args = dict(id="door", audience="elsewhere", purpose="study")
        h = self.request("preview", **args)["authorize"]
        self.request("release", **args, authorize="wrong", ack=True, status=409)
        packet = self.request("release", **args, authorize=h, ack=True)["bytes"]
        self.cwd = self.base / "recipient"
        self.cwd.mkdir()
        self.call("create", "elsewhere")
        self.start()
        inputs = dict(hash=h, packet=packet, source="canal", purpose="study", ack=True)
        self.assertEqual(self.request("import", **inputs)["status"], "historical")
        self.assertEqual(self.request("state")["decisions"], [])
        self.request("withdraw", **inputs)
        self.request("read", **inputs, status=409)
        self.assertNotIn("No account", json.dumps(self.request("state")))


if __name__ == "__main__":
    unittest.main()
