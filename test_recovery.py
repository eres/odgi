"""Synthetic initiative recovery exercises. No external accounts or models."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from odgi import recovery, turn_context
from odgi.initiatives import Library, read_pin
from odgi.store import Refusal, digest, encode


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        env = patch.dict(os.environ, HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(os.umask, os.umask(0o077))
        self.folder = self.home / "garden"
        self.folder.mkdir()
        self.path = self.folder / "ROADMAP.md"
        self.text = ("# Roadmap\n## Rain garden\nGoal: Save water\nDecision: Keep the pond\n"
                     "Pending: Test overflow\nStatus: Draft\nUpdated: 2026-01-10\n## Terrace\nGoal: Shade")
        self.path.write_text(self.text)
        (self.folder / "unselected.md").write_text("Initiative: Confidential")
        self.lib = Library([self.folder])
        self.addCleanup(self.lib.close)
        self.at = self.call("product", name="Garden", folder=0, files=["ROADMAP.md"])["at"]

    def call(self, action, **kwargs):
        return self.lib.call(dict(action=action, **kwargs))

    def rows(self, **kwargs):
        return self.call("suggest", **kwargs)["candidates"]

    def choose(self, row, choice, **kwargs):
        return self.call("recover", key=row["key"], revision=row["revision"], state=row["state"],
                         choice=choice, **kwargs)

    def test_review_refresh_and_restart(self):
        before = self.lib.path.read_bytes()
        row, other = self.rows()
        self.assertEqual(before, self.lib.path.read_bytes())
        self.assertEqual(row["objective"], "Save water")
        self.assertEqual(row["activity"], "2026-01-10")
        self.assertIn("Keep the pond", row["decisions"][0])
        self.assertNotIn("Shade", row["summary"])
        self.assertEqual(other["name"], "Terrace")
        at = self.choose(row, "create", status="Paused", type="Research")["at"]
        with self.assertRaises(Refusal):
            self.choose(row, "create", status="Draft", type="Other")
        self.call("brief", field="decisions", text="Wait for rain.", version=1)
        self.call("remember", text="Metric", version=2)
        self.call("draft", slot="idea", text="Note", view=[1, 1, 0, "none"], version=3)
        self.call("send", version=4)
        work = self.call("open")["work"]
        key, = work["artifacts"]
        first = work["artifacts"][key]["versions"][0]
        self.call("annotate", version=5, id=key, index=0, quote="pond", text="Depth?", revision=first["revision"])
        self.call("draft", slot="idea", text="Next", view=[0, 2, 0, "forward"], version=6)
        work = self.call("open")["work"]
        self.assertTrue(all(x["local"] for x in self.call("options").values()))
        self.assertTrue(turn_context.build(dict(text="edit", items=[], localOnly=True))[1])
        self.path.write_text(self.text + "\n## Rain garden\nPending: Revise drainage.")
        self.assertTrue(self.call("suggest")["gaps"])
        change = self.rows(recheck=True)[0]
        self.assertEqual(change["state"], "changed")
        self.choose(change, "refresh", target=at[1], recheck=True)
        for _ in range(3):
            self.assertEqual(self.choose(self.rows(recheck=True)[0], "refresh", target=at[1], recheck=True)["at"], at)
        self.path.unlink()
        self.assertTrue(self.call("suggest", recheck=True)["gaps"])
        again = Library()
        self.addCleanup(again.close)
        result = again.call(dict(action="open"))
        self.assertEqual(result["at"], at)
        last = result["work"]
        self.assertEqual(last["version"], 8)
        for field in ("messages", "annotations", "preferences", "briefs", "drafts", "layout"):
            self.assertEqual(last[field], work[field])
        self.assertEqual(last["briefs"][-1]["status"], "Paused")
        versions = last["artifacts"][key]["versions"]
        self.assertEqual(len(versions), 2)
        self.assertEqual(versions[0], first)
        self.assertIn("Revise drainage", versions[1]["text"])

    def test_duplicate_link_ignore_and_isolation(self):
        child = self.call("initiative", name="Ráin-Garden — Research", type="Other")
        row, other = self.rows()
        self.assertEqual(row["matches"], [child["at"][1]])
        with self.assertRaises(Refusal):
            self.choose(row, "create", type="Other", status="New")
        self.choose(other, "later")
        self.assertEqual(self.rows()[1]["state"], "later")
        self.choose(self.rows()[1], "ignore")
        self.assertEqual(self.rows()[1]["state"], "ignore")
        self.choose(self.rows()[1], "restore")
        self.assertEqual(self.rows()[1]["state"], "new")
        sibling = self.call("initiative", at=self.at, name="Sun", type="Other")
        self.call("attach", version=0, name="private.md", text="Initiative: Do not share")
        foreign = self.call("product", name="Nursery")["at"]
        self.assertFalse(self.rows())
        with self.assertRaises(Refusal):
            self.choose(row, "link", target=child["at"][1])
        self.call("open", at=self.at)
        self.assertEqual(len(self.rows()), 2)
        self.choose(row, "link", target=child["at"][1])
        self.assertEqual(self.call("open", at=child["at"])["work"]["briefs"], child["work"]["briefs"])
        self.assertFalse(self.call("open", at=sibling["at"])["work"]["artifacts"])
        self.assertFalse(self.rows(at=foreign))

    def test_stale_preview_and_changed_symlink(self):
        row = self.rows()[0]
        self.path.write_text("## Rain garden\nStatus: Closed")
        with self.assertRaises(Refusal):
            self.choose(row, "create", type="Other", status="New", recheck=True)
        self.path.unlink()
        self.path.symlink_to(self.folder / "unselected.md")
        self.assertFalse(self.rows(recheck=True))
        self.assertEqual(list(self.call("open")["contexts"]), ["product"])

    def test_structured_history_and_scope(self):
        self.call("attach", version=0, name="issues.json", text=json.dumps([
            dict(number=5, title="Rain garden", objective="Shelter", updatedAt="2026-02-20", body="Conflict: Cost?")]))
        self.call("artifact", version=1, name="Initiative: Pond", text="Pendiente: Revisar")
        row, _, pond = self.rows()
        self.assertIn("Contrastar", row["summary"])
        self.assertIn("Cost?", row["summary"])
        self.assertEqual(len(row["sources"]), 2)
        self.assertEqual(pond["name"], "Pond")
        prod = dict(contexts={"product": dict(sources=[], artifacts={})})
        pin = dict(scope="product", id="native:lake", kind="dgf", layer="memory", source="dgf history lake",
                   revision="a"*64, fields=dict(question="Iniciativa: Lago", outcome="Decisión: Conservar"))
        result = recovery.discover(prod, [pin, dict(pin, scope="related", id="other")], read_pin)
        case, = result["candidates"]
        self.assertEqual(case["decisions"], ["Decisión: Conservar"])
        self.assertEqual(len(case["sources"]), 1)

    def test_structural_signals_and_unsupported_files(self):
        content = self.folder / "content" / "cases" / "garden-path"
        content.mkdir(parents=True)
        page = content / "overview.md"
        page.write_text("Goal: Find the entrance")
        self.assertIn("content/cases/garden-path/overview.md", self.call("discover", folder=0)["files"])
        self.assertEqual(list(recovery.sections(dict(source="content/cases/garden-path/overview.md"),
                                                page.read_text())), [("garden path", ["Goal: Find the entrance"])])
        typed = content / "narrative.ts"
        typed.write_text('export const scene = "Shelter";')
        self.assertIn("content/cases/garden-path/narrative.ts", self.call("discover", folder=0)["files"])
        self.assertEqual(list(recovery.sections(dict(source="content/cases/garden-path/narrative.ts"),
                                               typed.read_text())), [("garden path", [typed.read_text()])])
        self.assertFalse(list(recovery.sections(dict(source="content/app.ts"), typed.read_text())))
        self.call("attach", version=0, name="issues.json", text="{bad")
        self.assertTrue(self.call("suggest")["gaps"])
        self.assertEqual(len(self.rows()), 2)

    def test_local_resume_and_fresh_decisions(self):
        row = self.rows()[0]
        at = self.choose(row, "create", status="Review", type="Other")["at"]
        self.call("draft", slot="idea", text="¿Dónde nos quedamos?", view=[0, 0, 0, "none"], version=1)
        self.call("send", version=2)
        ask = self.call("ask", at=at, version=3)
        self.assertTrue(ask["localOnly"])
        self.assertIn("Test overflow", turn_context.status(ask))
        self.assertTrue(turn_context.build(ask)[1])
        self.path.write_text(self.text.replace("Test overflow", "Measure the updated drain"))
        changed = self.rows(recheck=True)[0]
        self.choose(changed, "refresh", target=at[1], recheck=True)
        current = self.call("ask", at=at, version=4)
        output = turn_context.status(current)
        self.assertIn("Recuperación · v2", output)
        self.assertIn("Measure the updated drain", output)
        self.assertNotIn("Test overflow", output)
        self.assertEqual(len(self.rows(recheck=True)), 2)
        self.assertFalse(self.call("open", at=self.at)["work"].get("localOnly"))

    def test_git_pin_and_revocation(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.folder).decode().strip()
        git("init", "-q")
        git("add", "ROADMAP.md")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "Review (#23)")
        pin = dict(id="archive", source=self.path.name, root=str(self.folder), scope="product",
                   revision=digest(self.path.read_bytes()), commit=git("rev-parse", "HEAD"), history=True,
                   status="Historical")
        config = self.lib.home / "links.json"
        config.write_bytes(encode({self.at[0]: {"product": [pin]}}))
        self.path.unlink()
        case = self.rows()[0]
        self.assertIn("#23", case["summary"])
        self.assertNotIn(str(self.home), json.dumps(case))
        config.unlink()
        self.assertFalse(self.rows())


if __name__ == "__main__":
    unittest.main()
