import json
import os
import sys
import subprocess
from unittest import main

from test_project import Installed, ROOT


class Starter(Installed):
    def test_cancel(self):
        args = ("init", "--name", "canal")
        self.call(*args, "--dry-run")
        for stdin in (b"no\n", b"\n", b""):
            self.call(*args, stdin=stdin, code=0 if stdin else 130)
        self.assertEqual(list(self.cwd.iterdir()), [])
        self.assertEqual(list(self.base.iterdir()), [self.cwd])
        self.call("init", stdin=b"canal\n" + b"\n"*17 + b"yes\n")
        self.assertTrue((self.cwd / "governance/Principles.md").is_file())

    def test_rerun(self):
        bad = dict(name="lens", documents={"visibility": "good"}, check=["visibility", "good"])
        self.call("init", "--config", "-", "--yes", stdin=json.dumps(bad).encode(), code=3)
        self.call("init", stdin=b"lens\nPromise.md\nNew\n" + b"-\n"*7 + b"\nyes\n")
        self.call("check", "--set", "Promise.md", "New", code=3)
        self.call("check", "--set", "depth", "medium", code=5)
        self.assertEqual(self.result("init", "--dry-run")["check"], ["depth", "medium"])
        self.assertEqual(self.result("init", stdin=b"yes\n")["status"], "unchanged")

    def test_git(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.cwd, env=self.env)
        git("init", "-q")
        path = self.cwd / "House rules.md"
        path.write_text("Tracked")
        git("add", path.name)
        git("-c", "user.name=Fiction", "-c", "user.email=loom@example.invalid", "commit", "-qm", "Start")
        path.write_text("Staged")
        git("add", path.name)
        path.write_text("Edited")
        extra = self.cwd / "bag"
        extra.write_text("Unrelated")
        before = git("rev-parse", "HEAD"), git("ls-files", "-s")
        plan = (ROOT / "examples/workshop.json").read_bytes()
        args = ("init", "--config", "-", "--yes")
        self.assertEqual(self.result(*args, "--dry-run", stdin=plan)["git"], str(self.cwd))
        self.call(*args, stdin=plan)
        trial = self.cwd / "Trials.md"
        trial.write_text("Mine")
        self.call("decision", "add", "stitch", path.name, "Loop", "Reach")
        self.call("decision", "challenge", "stitch", "test")
        self.assertEqual(self.result(*args, stdin=plan)["status"], "unchanged")
        self.assertEqual(self.result("status")["decisions"]["stitch"]["holds"], 1)
        self.assertEqual((trial.read_text(), path.read_text(), extra.read_text()), ("Mine", "Edited", "Unrelated"))
        self.assertEqual(before, (git("rev-parse", "HEAD"), git("ls-files", "-s")))
        self.call("init", "--name", "other", "--yes", code=3)

    def test_recovery(self):
        plan = (ROOT / "examples/archive.json").read_bytes()
        script = """
import os,sys
from odgi import store
from odgi.project import main
os.chdir(sys.argv.pop())
atomic = store.atomic
def interrupt(path, *args, **kwargs):
    atomic(path, *args, **kwargs)
    if path.name == 'Principle.md':
        os._exit(73)
store.atomic = interrupt
main()
"""
        args = ("init", "--config", "-", "--yes")
        p = subprocess.run([sys.executable, "-B", "-c", script, *args, self.cwd], input=plan,
                           cwd=ROOT, env=self.env, capture_output=True)
        self.assertEqual(p.returncode, 73, p.stderr)
        self.call("status", code=3)
        path = self.cwd / "Principle.md"
        path.write_text("Edited while paused")
        self.call(*args, stdin=plan)
        self.assertEqual(path.read_text(), "Edited while paused")
        self.assertEqual(self.result("status")["product"]["finding"], "indeterminate")

    def test_layout(self):
        self.cwd = self.cwd / "nested"
        self.cwd.mkdir()
        self.call("init", "--yes", "--config", "-", stdin=(ROOT / "examples/walk.json").read_bytes())
        self.call("decision", "add", "door", "歩く/Quiet routes.md", "Lamp", "No bell required")
        self.commit()
        journal = self.call("history", "--markdown")
        self.assertIn(b"No bell required", journal)

    def test_alias(self):
        doc = self.cwd / "guide"
        doc.write_text("public")
        check = self.cwd / "result"
        os.link(doc, check)
        plan = json.dumps(dict(name="lens", documents={"guide": None}, check=["result", "public"])).encode()
        self.call("init", "--yes", "--config", "-", stdin=plan, code=3)
        check.unlink()
        self.call("init", "--yes", "--config", "-", stdin=plan)
        os.link(doc, check)
        self.call("check", code=5)

    def test_conflicts(self):
        args = ("init", "--config", "-", "--yes")
        (self.cwd / "link").symlink_to(self.base)
        for docs in ({"a": "", "a/b": ""}, {"../x": ""}, {"link/file": ""}, {".git/HEAD": ""},
                     {"lost": None}, {"same": "", "SAME": ""}, {".odgi/project.json": ""}):
            self.call(*args, stdin=json.dumps(dict(name="x", documents=docs)).encode(), code=3)
        self.call(*args, stdin=b'{"name":"a","name":"b","documents":{}}', code=3)
        self.assertFalse((self.base / ".odgi-local").exists())


if __name__ == "__main__":
    main()
