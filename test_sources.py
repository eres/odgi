"""Offline acceptance of the installed dispatcher on disposable files."""
import base64
import json
import os
import io
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace

from odgi import sources
import test_foundation


class Sources(test_foundation.Installed):
    api = test_foundation.Foundation.api

    def setUp(self):
        super().setUp()
        self.call("create", "reading")

    def row(self, name, body=None):
        args = dict(mode="reference", name=name)
        if body is not None:
            args.update(mode="copy", bytes=base64.b64encode(body).decode())
        item = self.api("inspect-source", **args)
        return dict(args, hash=item["hash"], category=item["category"], kind="Open question", note="Why?")

    def inventory(self):
        return self.api("state")["sources"]

    def update(self, rows, target="", stamp=None, refuse=False, ack=True):
        return self.api("save-sources", rows=json.dumps(rows), target=target,
                        stamp=stamp or self.inventory()["stamp"], ack=ack, refuse=refuse)

    def test_discovery(self):
        for name in ["brief.md", "研究/Principios.md", "research/observations.csv", "docs/decision.md",
                     ".git/config.json", "private/draft.md", "secrets.txt", "dist/index.md", "token.json",
                     "build/cache.csv", "node_modules/x.txt", "unreadable.txt", "keys/a.md", "contacts.csv"]:
            file = self.cwd / name
            file.parent.mkdir(exist_ok=True)
            file.write_text("safe")
        (self.cwd / "unreadable.txt").chmod(0)
        outside = self.base / "external.md"
        outside.write_text("outside")
        (self.cwd / "external.md").symlink_to(outside)
        (self.cwd / "link").symlink_to(self.base)
        os.link(outside, self.cwd / "copy.md")
        with (self.cwd / "large.txt").open("wb") as f:
            f.truncate(sources.LIMIT + 1)
        inventory = self.api("browse")
        self.assertEqual({i["name"] for i in inventory["files"]},
                         {"brief.md", "研究/Principios.md", "research/observations.csv", "docs/decision.md"})
        for path in ["../external.md", "copy.md", "external.md", "large.txt", "unreadable.txt", "private/draft.md"]:
            self.api("inspect-source", name=path, mode="reference", refuse=True)
        self.assertEqual(self.inventory()["items"], [])

    def test_preview(self):
        for name, raw in [("Brief.md", b"<b>raw</b>"), ("Vision.txt", b"Plain"), ("Report.json", b'{"n":3}'),
                          ("Data.csv", b"a,b"), ("Image.png", (Path(__file__).parent / "screenshots/overview-390.png").read_bytes()),
                          ("Photo.jpeg", (Path(__file__).parent / "screenshots/foundation-note-390.jpg").read_bytes()),
                          ("Book.pdf", b"%PDF-1.5\n/Type /Page\n%%EOF")]:
            self.row(name, raw)
        for name, raw in [("image.jpg", b"<svg>"), ("doc.pdf", b"not PDF"), ("user.env", b"key"),
                          ("draft.md", b'{"api_key":"fake"}'), ("note.txt", b"\xff"), ("bad.png", b"\x89PNG\r\n\x1a\n"),
                          ("note.txt", b"Authorization: Bearer example"), ("data.csv", b"password,email")]:
            self.api("inspect-source", mode="copy", name=name,
                     bytes=base64.b64encode(raw).decode(), refuse=True)

    def test_changes(self):
        file = self.cwd / "Versó.md"
        file.write_text("First")
        ref = self.row(file.name)
        copy = self.row("Draft.txt", b"Second")
        old = self.inventory()["stamp"]
        self.update([ref, copy], refuse=True, ack=False)
        self.update([ref, ref], refuse=True)
        self.assertFalse(self.inventory()["items"])
        added = self.update([ref, copy])
        first, second = added["items"]
        changed = self.api("edit-source", id=first["id"], stamp=added["stamp"], category="Research",
                           kind="Observation", note="A revised note", ack=True)
        self.assertEqual(changed["items"][0]["note"], "A revised note")
        self.update([], second["id"], stamp=added["stamp"], refuse=True)
        self.assertNotIn("bytes", second)
        self.update([], second["id"], stamp=old, refuse=True)
        file.write_text("Changed")
        self.assertEqual(self.inventory()["items"][0]["status"], "Changed")
        self.api("inspect-source", id=first["id"], refuse=True)
        self.update([ref], first["id"], refuse=True)
        self.update([self.row(file.name)], first["id"])
        self.update([], second["id"])
        self.assertEqual(file.read_text(), "Changed")
        file.unlink()
        self.assertEqual(self.inventory()["items"][0]["status"], "Unavailable")
        self.assertFalse(self.result("status")["decisions"])

    def test_consent(self):
        file = self.cwd / "reading.txt"
        file.write_text("Fictional content")
        item = self.update([self.row(file.name)])["items"][0]
        turn = dict(question="What is unknown?", selection=json.dumps(dict(ids=[item["id"]], stamp=self.inventory()["stamp"])))
        self.api("prepare", **turn, refuse=True)
        self.api("configure", provider="fiction")
        self.api("edit-source", id=item["id"], stamp=self.inventory()["stamp"], category="Research",
                 kind="Observation", note="", ack=True)
        self.api("prepare", **turn, refuse=True)
        turn["selection"] = json.dumps(dict(ids=[item["id"]], stamp=self.inventory()["stamp"]))
        out = self.api("prepare", **turn)
        self.assertEqual(out["request"], {"question": turn["question"]})
        send = dict(turn, ack=True, authorize=out["authorize"])
        self.api("send", **dict(send, ack=False), refuse=True)
        file.write_text("Changed")
        self.api("send", **send, refuse=True)
        file.write_text("Fictional content")
        self.api("cancel")
        self.api("send", **send, refuse=True)
        send["authorize"] = self.api("prepare", **turn)["authorize"]
        self.api("send", **send)
        self.api("send", **send, refuse=True)
        self.call("decision", "add", "read", file.name, "Read", "Access")
        self.call("decision", "challenge", "read", "Check permission")
        self.api("prepare", **turn, refuse=True)
        self.assertNotIn(turn["question"], self.api("journal"))

    def test_changed_pdf_never_rendered(self):
        raw = b"%PDF-1.5\n%%EOF"
        item = dict(name="Book.pdf", mode="copy", bytes=base64.b64encode(raw).decode(), id="book", hash="old")
        with patch.object(sources, "pdf_page") as render:
            request = dict(action="inspect-source", id="book")
            with self.assertRaises(sources.Refusal):
                sources.dispatch(dict(sources=[item]), request)
            item["hash"] = sources.digest(raw)
            sources.dispatch(dict(sources=[item]), dict(request, excerpt=True))
            render.assert_not_called()

    def test_picker_startup(self):
        child = MagicMock()
        choice = SimpleNamespace(returncode=0, stdout=str(self.cwd)+"\n")
        with patch.object(sources.sys, "platform", "darwin"), patch.object(sources.sys, "argv", [str(self.app)]), \
                patch.object(sources.subprocess, "run", return_value=choice), \
                patch.object(sources.subprocess, "Popen", return_value=child), \
                patch.object(sources.select, "select", return_value=([1], [], [])), \
                patch.object(sources.webbrowser, "open_new_tab", return_value=True) as browser:
            child.stdout = io.BytesIO(b"ready\nhttp://127.0.0.1:8000/#" + b"a"*64 + b"\n")
            self.assertTrue(sources.choose_project()["opened"])
            browser.assert_called_once()
            child.stdout = io.BytesIO(b"")
            child.poll.return_value = None
            with self.assertRaises(sources.Refusal):
                sources.choose_project()
            child.terminate.assert_called_once()
            browser.assert_called_once()

    def test_picker_cancel(self):
        with patch.object(sources.sys, "platform", "darwin"), patch.object(sources.subprocess, "run",
                return_value=SimpleNamespace(returncode=1)) as pick, patch.object(sources.subprocess, "Popen") as launch:
            self.assertFalse(sources.choose_project()["opened"])
            pick.assert_called_once()
            launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
