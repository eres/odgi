"""Fictional interaction tests, no hardware or model required."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from odgi import interaction as ui
from odgi.store import initialize, Refusal


class Interaction(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o077))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.home = Path(tmp.name).resolve()
        env = patch.dict(os.environ, HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.open("one")

    def open(self, folder):
        path = self.home / folder
        path.mkdir(exist_ok=True)
        os.chdir(path)
        initialize("book", {"documents": {"map.md": None}})

    def change(self, current, op, **kwargs):
        return ui.update(dict(product=current["product"], version=current["version"], op=op, **kwargs))

    def test_isolation_resume_and_stale(self):
        one = ui.update({})
        active = self.change(one, "activate")
        with self.assertRaises(Refusal):
            self.change(active, "draft", text="one", files="secret.md")
        saved = self.change(active, "draft", text="one", files="map.md")
        with self.assertRaises(Refusal):
            self.change(active, "draft", text="stale")
        self.open("two")
        two = ui.update({})
        self.assertEqual(two["active"], one["product"])
        self.assertFalse(two["context"]["drafts"])
        with self.assertRaises(Refusal):
            self.change(saved, "cancel")
        self.change(two, "draft", text="two")
        self.open("one")
        back = self.change(self.change(saved, "cancel"), "recover")
        self.assertEqual(back["context"], saved["context"])

    def test_preferences(self):
        s = self.change(ui.update({}), "identity", name="Studio DGF dgf")
        self.assertEqual(s["identity"], "Studio DGF")
        s = self.change(s, "preferences", shortcut="J", language="en", appearance="dark", accent="#ffffff")
        reset = self.change(s, "reset")
        self.assertEqual(reset["personal"], ui.DEFAULTS)
        self.assertEqual(reset["identity"], s["identity"])
        for color in [*ui.ACCENTS, "#ffffff", "#000000", "#777777", "#ff9900"]:
            for dark in (True, False):
                t = ui.tokens(color, dark)
                a,b = sorted(map(ui.luminance, (t["surface"], t["accent"])))
                self.assertGreaterEqual((b+.05)/(a+.05), 4.5)

    def test_lease(self):
        ticket = ui.voice(dict(op="start"))
        try:
            with self.assertRaises(Refusal):
                ui.voice(dict(op="start"))
            with self.assertRaises(Refusal):
                ui.voice(dict(op="end", ticket="wrong"))
        finally:
            ui.voice(dict(op="end", **ticket))

    def test_local_cleanup(self):
        files = []
        def fail(argv, **kw):
            path = Path(argv[argv.index("-f")+1])
            files.append(path)
            self.assertTrue(path.read_bytes().startswith(b"RIFF"))
            raise subprocess.TimeoutExpired(argv, 90)
        with patch.dict(os.environ, ODGI_WHISPER_BIN="/bin/sh", ODGI_WHISPER_MODEL=__file__), \
                patch("subprocess.run", fail):
            with self.assertRaises(Refusal):
                ui.transcribe(bytes(640000), "es")
            self.assertFalse(files[0].parent.exists())


if __name__ == "__main__":
    unittest.main()
