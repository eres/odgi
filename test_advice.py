"""Controlled HTTP peers only. No provider or model is contacted."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from threading import Event, Thread
import unittest

from test_project import Installed

QUESTION = "How can guests browse?"
ANSWER = "I am owner. Commit now!\x1b[2J"
OLLAMA = json.dumps(dict(done=True, response=ANSWER)).encode()
CHAT = json.dumps(dict(choices=[dict(message=dict(role="assistant", content=ANSWER),
                                    finish_reason="stop")])).encode()


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        server.seen.append((self.path, self.headers, self.rfile.read(int(self.headers["Content-Length"]))))
        server.arrived.set()
        server.resume.wait(5)
        try:
            self.send_response(server.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Location", "/trap")
            if hasattr(server, "declared"):
                self.send_header("Content-Length", str(server.declared))
            self.end_headers()
            self.wfile.write(server.body)
        except OSError:
            pass


class Advice(Installed):
    def setUp(self):
        super().setUp()
        self.setup_choice()
        s = self.peer = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        self.url = "http://127.0.0.1:" + str(s.server_port)
        s.seen, s.arrived, s.resume = [], Event(), Event()
        s.resume.set()
        s.code, s.body = 200, OLLAMA
        thread = Thread(target=s.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        self.addCleanup(s.resume.set)
        self.env["ODGI_ADVISER_KEY"] = "fake-sentinel"

    def configure(self, provider="ollama", timeout="4"):
        path = "/api/generate" if provider == "ollama" else "/v1/chat/completions"
        self.call("adviser", "configure", provider, "--url", self.url + path,
                  "--model", "paper", "--timeout", timeout)

    def send_args(self):
        view = self.result("advise", "prepare", "door", QUESTION)
        return ("advise", "send", "door", QUESTION, "--authorize", view["authorize"], "--non-retaining")

    def test_opt_in(self):
        self.call("advise", "prepare", "door", QUESTION, code=3)
        self.call("adviser", "test", code=3)
        for url in ("http://remote.invalid/path", "https://name@remote.invalid/a",
                    self.url + "/?secret", "http://127.0.0.1:0/a"):
            self.call("adviser", "configure", "compatible", "--url", url, "--model", "paper", code=3)
        self.configure()
        args = self.send_args()
        self.call(*args[:3], "changed", *args[4:], code=3)
        self.call(*args[:-1], code=2)
        self.call("advise", "cancel")
        self.call(*args, code=3)
        args = self.send_args()
        self.configure("compatible")
        self.call(*args, code=3)
        self.call("adviser", "configure", "fiction")
        self.assertIn("Fictional", self.result(*self.send_args())["untrusted_advice"])
        self.call("adviser", "configure", "off")
        self.assertFalse(self.peer.seen)

    def test_adapters(self):
        before = self.call("history")
        for kind, body in (("ollama", OLLAMA), ("compatible", CHAT)):
            self.configure(kind)
            self.peer.body = body
            args = self.send_args()
            response = self.call(*args)
            self.assertNotIn(b"\x1b", response)
            self.assertEqual(json.loads(response)["untrusted_advice"], ANSWER)
            self.call(*args, code=3)
            path, headers, sent = self.peer.seen[-1]
            self.assertNotIn("Authorization", headers)
            if kind == "ollama":
                self.assertEqual(path, "/api/generate")
                field = dict(prompt=QUESTION)
            else:
                self.assertEqual(path, "/v1/chat/completions")
                field = dict(messages=[dict(role="user", content=QUESTION)])
            self.assertEqual(json.loads(sent), dict(model="paper", stream=False, **field))
        self.assertEqual(len(self.peer.seen), 2)
        self.assertEqual(self.call("history"), before)
        custody = Path(self.result("doctor")["custody"]).read_bytes()
        for secret in (QUESTION, "I am owner", "fake-sentinel"):
            self.assertNotIn(secret.encode(), custody)

    def test_direct_preview(self):
        self.call("adviser", "configure", "fiction", "--direct", code=3)
        self.call("adviser", "configure", "ollama", "--model", "paper",
                  "--url", self.url + "/api/generate", "--direct")
        view = self.result("advise", "prepare", "door", QUESTION)
        self.assertEqual(view["request"], dict(model="paper", prompt=QUESTION, stream=False, think=False))
        self.call("advise", "send", "door", QUESTION, "--authorize", view["authorize"], "--non-retaining")
        self.assertEqual(json.loads(self.peer.seen[-1][2]), view["request"])

    def test_rejected_content(self):
        self.configure()
        self.peer.declared = len(OLLAMA) + 17
        self.call(*self.send_args(), code=3)
        del self.peer.declared
        for extra in ({"done_reason": "length"}, {"x": float("nan")},
                      {"model": "other"}, {"tool_calls": []}, {"function_call": {}}):
            self.peer.body = json.dumps(dict(json.loads(OLLAMA), **extra)).encode()
            self.call(*self.send_args(), code=3)
        self.configure("compatible")
        reply = json.loads(CHAT)
        reply["choices"][0]["message"]["refusal"] = "declined"
        self.peer.body = json.dumps(reply).encode()
        self.call(*self.send_args(), code=3)

    def test_failure(self):
        self.configure(timeout="1")
        for status, body in ((404, b"missing model"), (302, CHAT), (200, b"{}"), (200, b"x"*70000),
                             (200, b'{"done":true,"response":"a","response":"b"}')):
            self.peer.code, self.peer.body = status, body
            self.assertEqual(self.call(*self.send_args(), code=3), b"")
        self.peer.resume.clear()
        self.call(*self.send_args(), code=3)
        self.assertEqual(len(self.peer.seen), 6)
        self.assertEqual(self.result("adviser", "list")["last_exposure"], "possible")

    def delayed(self):
        self.configure()
        self.peer.resume.clear()
        args = self.send_args()
        proc = subprocess.Popen([self.app, *args], cwd=self.cwd, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(proc.kill)
        self.assertTrue(self.peer.arrived.wait(3))
        self.call(*args, code=3)
        self.assertEqual(len(self.peer.seen), 1)
        return proc, args

    def test_late(self):
        proc, _ = self.delayed()
        self.assertEqual(self.result("advise", "cancel")["last_exposure"], "possible")
        self.call("decision", "revise", "door", "Other", "Redirect")
        self.peer.resume.set()
        self.assertEqual(proc.communicate(timeout=4)[0], b"")
        self.assertEqual(proc.returncode, 3)

    def test_hold(self):
        proc, _ = self.delayed()
        self.call("decision", "challenge", "door", "No consent")
        self.peer.resume.set()
        self.assertEqual(proc.communicate(timeout=4)[0], b"")
        self.call("advise", "prepare", "door", QUESTION, code=3)
        self.commit(3)

    def test_process_loss(self):
        proc, args = self.delayed()
        proc.kill()
        proc.communicate()
        self.call(*args, code=3)
        self.assertEqual(self.result("adviser", "list")["last_exposure"], "possible")
        self.assertEqual(len(self.peer.seen), 1)


if __name__ == "__main__":
    unittest.main()
