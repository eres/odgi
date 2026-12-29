"""Fictional exercises through the installed dispatch boundary, without a listening socket."""
import json
import subprocess
import sys
import unittest

from test_project import Installed

DISPATCH = """
import json, sys, os
os.umask(0o077)
sys.path.insert(0,sys.argv[1])
from odgi import ui, store
try:
    output = ui.dispatch(json.load(sys.stdin), lambda x: print(json.dumps(x)))
    if output is not None: print(json.dumps(output))
except store.Refusal as e:
    print(json.dumps({"refusal":str(e)}))
"""


class Foundation(Installed):
    def api(self, action, refuse=False, **args):
        p = subprocess.run([sys.executable, "-IB", "-c", DISPATCH, self.app], cwd=self.cwd,
                           env=self.env, input=json.dumps(dict(action=action, **args)),
                           text=True, capture_output=True, check=True)
        out = json.loads(p.stdout)
        self.assertEqual("refusal" in out, refuse, out)
        return out

    def book(self):
        return self.api("state")["foundation"]

    def note(self, key, value):
        return self.api("note", stamp=self.book()["stamp"], field=key, value=value, step="review")

    def propose(self, kind="principle", parent=""):
        args = dict(stamp=self.book()["stamp"], kind=kind, parent=parent)
        out = self.api("outline", **args)
        self.assertFalse((self.cwd / out["path"]).exists())
        self.api("propose", **args, proof=out["proof"], ack=False, refuse=True)
        if kind == "principle":
            self.api("propose", **args, proof=out["proof"], ack=True, refuse=True)
            self.assertFalse((self.cwd / out["path"]).exists())
        return self.api("propose", **args, proof=out["proof"], ack=True, upgrade=True)

    def test_library(self):
        plan = dict(name="tools", paths="", templates=False)
        preview = self.api("plan", **plan)
        self.assertEqual(list(self.cwd.iterdir()), [])
        self.api("apply", **plan, proof=preview["proof"], ack=True)
        original = "  Find a ladder.\nEven on loan.  "
        first = self.note("intent", original)
        self.note("intent", "Find any tool")
        self.assertEqual(self.book()["original"], original)
        self.api("note", stamp=first["stamp"], field="intent", value="lost", step="text", refuse=True)
        for key, value in dict(text="Keep loans discoverable", scope="Active inventory",
                               reason="Planning matters", test="Can I find a borrowed ladder?",
                               first="Show a due date", second="Keep a directory").items():
            self.note(key, value)
        self.api("outcome", stamp=self.book()["stamp"], outcome="Deferred", why="Check training", step="review")
        self.note("text", "Keep tools discoverable")
        self.assertEqual(self.book()["log"][0]["notes"]["text"], "Keep loans discoverable")
        folder = self.cwd / "governance"
        folder.mkdir()
        old = folder / "principle-1.md"
        old.write_text("Preserve")
        d = self.propose()
        self.assertFalse(self.api("state")["strict"])
        self.assertEqual(old.read_text(), "Preserve")
        self.assertEqual(d["id"], "principle-2")
        self.api("configure", provider="ollama", model="fiction-only")
        turn = dict(id=d["id"], question="Suggest an alternative.")
        preview = self.api("prepare", **turn)
        self.assertEqual(preview["destination"]["url"], "http://127.0.0.1:11434/api/generate")
        self.assertEqual(preview["request"], dict(model="fiction-only", prompt=turn["question"], stream=False))
        self.api("cancel")
        self.api("send", **turn, ack=True, authorize=preview["authorize"], refuse=True)
        self.api("configure", provider="fiction")
        preview = self.api("prepare", **turn)
        args = dict(**turn, ack=True, authorize=preview["authorize"])
        self.assertIn("Fictional", self.api("send", **args)["untrusted_advice"])
        self.api("send", **args, refuse=True)
        self.assertNotIn(turn["question"], self.api("journal"))
        self.call("decision", "challenge", d["id"], "Training missing")
        self.api("prepare", **turn, refuse=True)
        held = self.api("state")["decisions"][0]
        self.api("commit", id=d["id"], at=held["revision"], ack=True, refuse=True)
        self.api("resolve", id=d["id"], at=held["revision"], disposition="Simulated outside review", ack=True)
        current = self.result("decision", "show", d["id"])
        self.assertEqual(current["standing"], "open")
        self.call("decision", "commit", d["id"], "--at", current["revision"], "--confirm")
        self.note("guide", "Show loan status")
        g = self.propose("guideline", d["id"])
        self.assertEqual(g["standing"], "open")
        source = self.cwd / d["principle"]
        original_file = source.read_bytes()
        source.write_text("External edit")
        self.api("commit", id=g["id"], at=g["revision"], ack=True, refuse=True)
        fresh = self.result("decision", "show", g["id"])
        self.assertFalse(fresh["source_current"])
        self.call("decision", "commit", g["id"], "--at", fresh["revision"], "--confirm", code=3)
        source.write_bytes(original_file)
        self.api("commit", id=g["id"], at=g["revision"], ack=True)
        self.call("decision", "revise", d["id"], "Different", "Other")
        self.call("export", g["id"], "other", "Check", code=3)
        self.note("text", "Hide unavailable items")
        self.assertEqual(self.book()["records"][0]["notes"]["text"], d["choice"])
        self.assertIn(d["choice"], self.api("journal"))
        self.assertIn("Training missing", self.api("journal"))
        old = self.api("fork", id=d["id"], stamp=self.book()["stamp"], ack=True, step="review")
        self.call("review-policy", "--require-renewal")
        self.assertTrue(self.api("state")["strict"])
        self.assertEqual(old["notes"]["text"], "Keep tools discoverable")
        self.assertEqual(old["log"][-1]["notes"]["text"], "Hide unavailable items")

    def test_transit(self):
        self.call("create", "nightbus")
        self.call("review-policy", "--require-renewal")
        for key, value in dict(text="Keep a safe return visible", scope="Night routes",
                               reason="Avoid stranding riders", test="What if the final bus is cancelled?").items():
            self.note(key, value)
        args = dict(stamp=self.book()["stamp"], kind="principle")
        plan = self.api("outline", **args)
        self.note("scope", "Night routes after 10pm")
        self.api("propose", **args, proof=plan["proof"], ack=True, refuse=True)
        d = self.propose()
        self.assertTrue(self.api("state")["strict"])
        (self.cwd / d["principle"]).write_text("External edit")
        self.api("commit", id=d["id"], at=d["revision"], ack=True, refuse=True)
        self.assertNotEqual(self.book()["records"][0]["hash"],
                            self.api("state")["decisions"][0]["current"][d["principle"]])
        self.cwd = self.base / "second"
        self.cwd.mkdir()
        self.call("create", "other")
        self.assertFalse(self.book()["notes"])
        self.assertFalse(self.book()["records"])
        for name in ("authority-and-scope", "design-principles", "design-intelligence"):
            self.assertIn("Discussion draft", self.api("guide", name=name)["text"])


if __name__ == "__main__":
    unittest.main()
