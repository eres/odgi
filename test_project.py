"""Separate processes using the installed zipapp and isolated home directories."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from odgi import store

ROOT = Path(__file__).resolve().parent


class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.app = Path(tmp.name) / "odgi"
        subprocess.run([sys.executable, "-B", ROOT / "install.py", cls.app], check=True)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.cwd = self.base / "市 canal"
        self.cwd.mkdir()
        self.env = dict(HOME=str(self.base), PATH=os.environ["PATH"])

    def call(self, *args, code=0, stdin=None):
        p = subprocess.run([self.app, *args], cwd=self.cwd, env=self.env, input=stdin,
                           capture_output=True, timeout=10)
        self.assertEqual(p.returncode, code, (args, p.stderr, p.stdout))
        self.assertNotIn(b"Traceback", p.stderr)
        return p.stdout

    def result(self, *args, **kwargs):
        return json.loads(self.call("--json", *args, **kwargs))

    def setup_choice(self):
        self.call("create", "canal")
        (self.cwd / "Our rule.md").write_text("Browse anonymously")
        self.call("decision", "add", "door", "Our rule.md", "Public", "No account")

    def revision(self):
        return self.result("decision", "show", "door")["revision"]

    def commit(self, code=0):
        self.call("decision", "commit", "door", "--at", self.revision(), "--confirm", code=code)


class Project(Installed):
    def test_holds(self):
        self.setup_choice()
        (self.cwd / "report").write_text("private")
        self.call("evidence", "add", "door", "report")
        self.call("decision", "challenge", "door", "unsafe")
        rev = self.revision()
        self.call("decision", "challenge", "door", "unreviewed")
        resolve = ("decision", "resolve", "door", "Independent repairs verified", "--reviewed", "--at")
        self.call(*resolve, rev, code=3)
        rev = self.revision()
        (self.cwd / "Our rule.md").write_text("different")
        self.call(*resolve, rev, code=3)
        self.commit(3)
        self.assertEqual(self.result("status")["decisions"]["door"]["holds"], 2)
        self.call(*resolve, self.revision())
        self.assertEqual(self.result("decision", "show", "door")["standing"], "open")
        (self.cwd / "report").unlink()
        self.commit(3)
        (self.cwd / "report").write_text("private")
        self.commit()
        self.assertIn(b"No account", self.call("history", "--markdown"))
        self.call("decision", "challenge", "door", "post")
        self.call("export", "door", "map", "study", code=3)

    def test_no_empty_reason(self):
        self.setup_choice()
        self.call("decision", "add", "blank", "Our rule.md", "Anonymous pattern", "   ", code=3)
        self.call("decision", "revise", "door", "  ", "Test", code=3)
        self.assertEqual(self.result("decision", "show", "door")["choice"], "Public")

    def test_product(self):
        self.setup_choice()
        self.call("check", "--set", "access", "public", code=5)
        self.commit(3)
        path = self.cwd / "access"
        path.write_text("sign-in")
        self.call("check", code=4)
        self.commit(3)
        path.write_text("public\n")
        self.call("check")
        self.commit()

    def test_exchange(self):
        self.setup_choice()
        (self.cwd / "secret").write_text("private token")
        self.call("evidence", "add", "door", "secret")
        self.commit()
        export = ("export", "door", "map", "study")
        auth = self.result(*export)["authorize"]
        self.call(*export, "--authorize", "wrong", code=3)
        wire = self.call(*export, "--authorize", auth)
        self.assertNotIn(b"secret", wire)
        self.assertNotIn(b"private", wire)
        (self.cwd / "wire").write_bytes(wire)
        self.call("validate", "wire")
        args = ("wire", "canal", "study", "--authorize", auth)
        self.call("import", *args, code=3)
        self.cwd = self.base / "other"
        self.cwd.mkdir()
        self.call("create", "map")
        (self.cwd / "wire").write_bytes(wire)
        self.call("import", "wire", "canal", "other", "--authorize", auth, code=3)
        self.assertEqual(self.result("import", *args)["display"], json.loads(wire))
        self.assertEqual(self.result("import", *args), {"status": "duplicate"})
        self.call("read", *args)
        self.call("read", *args[:-1], "revoked", code=3)
        self.assertEqual(self.result("status")["decisions"], {})
        self.assertEqual(self.result("history"), [])

    def test_reissue_and_withdrawal(self):
        self.setup_choice()
        self.commit()
        args = ("export", "door", "map", "study")
        first = self.result(*args)["authorize"]
        self.call("export", "door", "map", " ", code=3)
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as closed:
            lost = subprocess.run([self.app, *args, "--authorize", first], cwd=self.cwd, env=self.env,
                                  stdout=closed, stderr=subprocess.PIPE, timeout=10)
        self.assertEqual(lost.returncode, 6, lost.stderr)
        self.assertIn(b"Delivery uncertain", lost.stderr)
        self.call("decision", "revise", "door", "Titles", "Limit portraits")
        self.commit()
        second = self.result(*args)["authorize"]
        child = self.call(*args, "--authorize", second)
        self.call(*args, "--snapshot", "1", "--authorize", second, code=3)
        parent = self.call(*args, "--snapshot", "1", "--authorize", first)
        self.cwd = self.base / "recipient"
        self.cwd.mkdir()
        self.call("create", "map")
        (self.cwd / "first").write_bytes(parent)
        (self.cwd / "second").write_bytes(child)
        root = ("first", "canal", "study", "--authorize", first)
        leaf = ("second", "canal", "study", "--authorize", second)
        self.call("import", *leaf, code=3)
        self.call("import", *root)
        self.call("import", *leaf)
        self.call("read", *leaf)
        self.call("withdraw", *root[:3], "--sha256", second, code=3)
        self.call("withdraw", *root[:3], "--sha256", first)
        for record in (root, leaf):
            for op in ("read", "import"):
                self.assertEqual(self.call(op, *record, code=3), b"")

    def test_missing_custody(self):
        self.setup_choice()
        path = Path(self.result("doctor")["custody"])
        original = path.read_bytes()
        for corruption in (None, original[:-1]):
            if corruption is None:
                path.unlink()
            else:
                path.write_bytes(corruption)
                path.chmod(0o600)
            self.call("status", code=3)
            self.call("create", "canal", code=3)
        path.write_bytes(original)
        (self.cwd / store.MARKER).unlink()
        self.call("create", "canal", code=3)
        self.call("status", code=3)

    def test_bound_custody(self):
        self.setup_choice()
        rev = self.revision()
        self.cwd = self.base / "copy"
        self.cwd.mkdir()
        self.setup_choice()
        self.call("decision", "commit", "door", "--confirm", "--at", rev, code=3)
        self.commit()
        self.assertEqual(self.call("export", "door", "map", "study", "--authorize", "", code=3), b"")
        path = self.cwd / "Our rule.md"
        path.unlink()
        path.symlink_to(self.base / "outside")
        self.call("decision", "challenge", "door", "concern")
        self.assertEqual(self.result("status")["decisions"]["door"]["holds"], 1)
        path.unlink()
        path.write_text("Restored")
        self.call("decision", "add", "alias", path.name, "Public", "No account")
        self.call("decision", "commit", "alias", "--confirm", "--at",
                  self.result("decision", "show", "alias")["revision"], code=3)

    def test_interrupted(self):
        self.setup_choice()
        self.call("decision", "challenge", "door", "hold")
        path = Path(self.result("doctor")["custody"])
        data = path.read_bytes()
        with mock.patch.object(os, "replace", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                store.atomic(path, b"incomplete", replace=True)
        self.assertEqual(path.read_bytes(), data)
        self.commit(3)


if __name__ == "__main__":
    unittest.main()
