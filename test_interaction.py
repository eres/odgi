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

    def test_modes_and_instance_return(self):
        state = self.change(ui.update({}), "draft", text="original")
        for mode in ("dark", "light", "system"):
            state = self.change(state, "preferences", appearance=mode)
            self.assertEqual(ui.update({})["personal"]["appearance"], mode)
        other = self.change(state, "identity", instance="school", name="School")
        self.assertFalse(other["context"]["drafts"])
        self.assertNotIn("original", str(other))
        other = self.change(other, "draft", text="school")
        back = self.change(other, "identity", useDefault=True, name="book")
        self.assertEqual(back["context"], state["context"])
        self.assertNotIn("school", str(back["context"]))

    def test_partial_checkpoint_and_scope(self):
        start = ui.voice(dict(op="start"))
        def segment(n):
            return ui.voice(dict(op="segment", sequence=str(n), audio="AQE=", language="en", **start))
        with patch.object(ui, "transcribe", side_effect=["one", "", "two", Refusal("failed")]):
            segment(0)
            self.assertEqual(ui.voice(dict(op="list"))["items"], [])
            with self.assertRaises(Refusal):
                ui.voice(dict(op="discard", text="one", **start))
            with self.assertRaises(Refusal):
                segment(0)
            segment(1)
            segment(2)
            with self.assertRaises(Refusal):
                segment(3)
        ui.voice(dict(op="end", **start))
        item, = ui.voice(dict(op="list"))["items"]
        self.assertFalse(item["complete"])
        self.assertEqual(item["text"], "one two")
        self.open("two")
        self.assertFalse(ui.voice(dict(op="list"))["items"])
        with self.assertRaises(Refusal):
            ui.voice(dict(op="discard", **item))
        self.open("one")
        other = self.change(ui.update({}), "identity", instance="two", name="Garden")
        self.assertFalse(ui.voice(dict(op="list"))["items"])
        self.change(other, "identity", useDefault=True, name="book")
        self.assertEqual(ui.voice(dict(op="list"))["items"], [item])
        claim = ui.voice(dict(op="claim", **item))
        with self.assertRaises(Refusal):
            ui.voice(dict(op="claim", **item))
        ui.voice(dict(op="discard", **item, **claim))
        self.assertFalse(ui.voice(dict(op="list"))["items"])

    def test_cancel_and_expire(self):
        for cancel in (True, False):
            start = ui.voice(dict(op="start"))
            with patch.object(ui, "transcribe", return_value="private"):
                ui.voice(dict(op="segment", sequence="0", audio="AQE=", language="es", **start))
            ui.voice(dict(op="end", cancel=cancel, **start))
            self.assertEqual(len(ui.voice(dict(op="list"))["items"]), int(not cancel))
            with patch("odgi.interaction.time.time", return_value=1e12):
                self.assertFalse(ui.voice(dict(op="list"))["items"])
            self.assertFalse(list((self.home / ".odgi-local/voice-recovery").glob("*.json")))

    def test_cancel_during_recognition(self):
        start = ui.voice(dict(op="start"))

        def cancel(*args):
            ui.voice(dict(op="end", cancel=True, **start))
            return "late result"

        with patch.object(ui, "transcribe", side_effect=cancel), self.assertRaises(Refusal):
            ui.voice(dict(op="segment", sequence="0", audio="AQE=", language="es", **start))
        self.assertFalse(ui.voice(dict(op="list"))["items"])

    def test_switch_during_recognition(self):
        start = ui.voice(dict(op="start"))

        def switch(*args):
            self.change(ui.update({}), "identity", instance="school", name="School")
            return "original scope"

        with patch.object(ui, "transcribe", side_effect=switch), self.assertRaises(Refusal):
            ui.voice(dict(op="segment", sequence="0", audio="AQE=", language="es", **start))
        ui.voice(dict(op="end", **start))
        self.assertFalse(ui.voice(dict(op="list"))["items"])
        self.change(ui.update({}), "identity", useDefault=True, name="book")
        item, = ui.voice(dict(op="list"))["items"]
        self.assertEqual(item["text"], "original scope")
        self.assertEqual(item["scope"], start["scope"])
        claim = ui.voice(dict(op="claim", **item))
        ui.voice(dict(op="discard", **item, **claim))

    def test_clean_success_and_silence(self):
        files = []
        def success(argv, **kw):
            files.append(Path(argv[argv.index("-f")+1]))
            return subprocess.CompletedProcess(argv, 0, stdout=b"[MUSIC] real words")
        with patch.dict(os.environ, ODGI_WHISPER_BIN="/bin/sh", ODGI_WHISPER_MODEL=__file__), \
                patch("subprocess.run", success):
            self.assertEqual(ui.transcribe(bytes(640000), "en"), "")
            self.assertEqual(ui.transcribe(b"xx", "en"), "[MUSIC] real words")
        self.assertEqual(len(files), 1)
        self.assertFalse(files[0].parent.exists())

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
                ui.transcribe(b"x" * 640000, "es")
            self.assertFalse(files[0].parent.exists())


if __name__ == "__main__":
    unittest.main()
