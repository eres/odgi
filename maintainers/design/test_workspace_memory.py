"""Regression coverage for the maintainer-only Workspace Memory integration."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from odgi.memory import Memory
from odgi.store import Refusal, digest
from package import verified
from maintainers.design import workspace_memory as ws


class Continuity(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / "source"
        self.manifest = self.root / ws.MANIFEST.relative_to(ws.ROOT)
        for name in (*ws.SOURCES, ws.MANIFEST.relative_to(ws.ROOT)):
            copy = self.root / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ws.ROOT / name, copy)
        paths = patch.multiple(ws, ROOT=self.root, MANIFEST=self.manifest)
        paths.start()
        self.addCleanup(paths.stop)
        self.profile = ws.register(self.home / "private")
        self.cache = self.profile.parent / "memory.sqlite"
        self.service = ws.WorkspaceService(self.profile)

    def sync(self):
        return ws.update("sync", self.profile)

    def search(self, **filters):
        return self.service.call("search", filters)["result"]

    def test_first_sync_and_incremental_update(self):
        self.assertEqual(ws.update("status", self.profile)["index"], "missing")
        with self.assertRaises(OSError):
            self.service.call("resume", {})
        first = self.sync()
        count = len(json.loads(self.manifest.read_bytes()))
        self.assertEqual(len(first["changed"]), count)
        previous, = self.search(id="personalization-open")
        source = self.root / previous["source"]
        source.write_bytes(source.read_bytes().replace(b"full layout editor", b"comprehensive layout editor"))
        change = ws.update("status", self.profile)
        self.assertEqual(change["index"], "stale")
        self.assertNotIn("workspace-principles", change["changed"])
        with self.assertRaisesRegex(Refusal, "stale"):
            self.search()
        self.assertEqual(self.sync()["changed"], change["changed"])
        new, = self.search(source=previous["source"], id=previous["id"], revision=digest(source.read_bytes()))
        self.assertIn("comprehensive layout editor", new["fields"]["text"])
        self.assertNotEqual(previous["revision"], new["revision"])
        self.assertFalse(self.search(id=previous["id"], revision=previous["revision"]))
        before = self.cache.stat().st_mtime_ns
        self.assertEqual(self.sync(), dict(changed=[], removed=[], unchanged=count, missing_sources=[]))
        self.assertEqual(self.cache.stat().st_mtime_ns, before)

    def test_authority_and_exact_provenance(self):
        self.sync()
        rows = {row["id"]: row for row in self.search()}
        for key, state in {
            "continuity-challenge": "reported-observation", "continuity-lesson": "candidate",
            "onboarding-incident": "observed-implementation", "onboarding-decision": "human-direction",
            "onboarding-learning": "candidate",
            "chatgpt-plan-case": "observed-implementation", "chatgpt-plan-learning": "candidate",
            "intelligence-selection-decision": "human-direction",
            "workspace-composition": "human-direction", "workspace-principles": "agreed-principles",
            "adaptive-proposal": "proposal", "trial-hypotheses": "hypothesis",
            "composition-set-aside": "set-aside", "composition-outcome": "outcome-unknown",
            "implementation-evidence": "observed-implementation", "first-evaluation": "evaluation-proposal",
            "experience-access-observation": "observed-implementation", "experience-access-lesson": "candidate",
            "service-connection-observation": "observed-implementation", "service-connection-lesson": "candidate",
        }.items():
            row = rows[key]
            self.assertEqual(row["status"], state)
            raw = (self.root / row["source"]).read_bytes()
            self.assertEqual(row["revision"], digest(raw))
            start, stop = row["fields"]["lines"]
            self.assertEqual(row["fields"]["text"], "".join(raw.decode().splitlines(keepends=True)[start - 1:stop]))
            self.assertEqual(self.service.call("evidence", dict(id=key, revision=row["revision"]))["result"], [row])
        self.assertEqual(rows["workspace-composition"]["source"], rows["trial-hypotheses"]["source"])
        self.assertNotIn("Human direction", rows["trial-hypotheses"]["fields"]["text"])
        source = self.root / rows["workspace-composition"]["source"]
        source.write_bytes(source.read_bytes().replace(b"narrower contextual", b"contextual"))
        with self.assertRaisesRegex(Refusal, "human review"):
            self.sync()
        with self.assertRaisesRegex(Refusal, "human review"):
            self.search()

    def test_deleted_and_revoked(self):
        self.sync()
        path = "maintainers/design/adaptive-interaction.md"
        (self.root / path).unlink()
        delta = ws.update("status", self.profile)
        self.assertEqual(delta["missing_sources"], [path])
        self.assertIn("first-evaluation", delta["removed"])
        with self.assertRaisesRegex(Refusal, "stale"):
            self.service.call("resume", {})
        self.assertEqual(self.sync()["removed"], delta["removed"])
        reply = self.service.call("resume", {})
        self.assertEqual(reply["missing_sources"], [path])
        self.assertIn("first-evaluation", reply["result"]["missing_context"])
        self.assertFalse(self.search(source=path))
        entries = json.loads(self.manifest.read_bytes())
        self.manifest.write_text(json.dumps([r for r in entries if r["id"] != "pending-question"]))
        with self.assertRaisesRegex(Refusal, "stale"):
            self.search()
        self.assertEqual(self.sync()["removed"], ["pending-question"])
        self.assertFalse(self.search(id="pending-question"))
        self.assertIn("pending-question", self.service.call("resume", {})["result"]["missing_context"])

    def test_failed_update_cannot_serve_stale_rows(self):
        self.sync()
        before = self.cache.read_bytes()
        path = self.root / "docs/practice/base-dgf.md"
        real_open = os.open

        def inaccessible(candidate, *args, **kwargs):
            if candidate == path:
                raise PermissionError("fixture source unavailable")
            return real_open(candidate, *args, **kwargs)

        with patch("odgi.memory.os.open", side_effect=inaccessible):
            with self.assertRaises(PermissionError):
                self.sync()
            with self.assertRaises(PermissionError):
                self.search()
        self.assertEqual(before, self.cache.read_bytes())
        original = path.read_bytes()
        path.write_bytes(b"\xff")
        with self.assertRaises(UnicodeError):
            self.sync()
        with self.assertRaises(UnicodeError):
            self.service.call("resume", {})
        self.assertEqual(before, self.cache.read_bytes())
        path.write_bytes(original + b"\n")
        self.assertEqual(self.sync()["changed"], ["dgf-scopes"])
        self.assertEqual(ws.update("status", self.profile)["index"], "current")

    def test_failed_write_rolls_back_and_read_refuses(self):
        self.sync()
        old = self.search()
        path = self.root / "docs/practice/base-dgf.md"
        path.write_bytes(path.read_bytes() + b"\n")
        with Memory(self.cache) as memory, memory.db as db:
            db.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON documents "
                       "BEGIN SELECT RAISE(ABORT, 'fixture failed to write'); END")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "failed to write"):
            self.sync()
        with self.assertRaisesRegex(Refusal, "stale"):
            self.search()
        with Memory(self.cache, readonly=True) as memory:
            self.assertEqual(old, memory.search(ws.PRODUCT))
        with Memory(self.cache) as memory, memory.db as db:
            db.execute("DROP TRIGGER fail_insert")
        self.assertEqual(self.sync()["changed"], ["dgf-scopes"])

    def test_isolation_and_no_configuration_overwrite(self):
        self.sync()
        with self.assertRaises(FileExistsError):
            ws.register(self.profile.parent)
        with self.assertRaises(Refusal):
            ws.register(self.root / "profile")
        with self.assertRaises(Refusal):
            self.search(product="founder-private")
        with self.assertRaises(Refusal):
            self.service.call("propose_change", {})
        with Memory(self.cache, readonly=True) as cache:
            self.assertEqual(cache.search("another-product"), [])
        entries = json.loads(self.manifest.read_bytes())
        entries[0]["source"] = "../studio.md"
        self.manifest.write_text(json.dumps(entries))
        with self.assertRaisesRegex(Refusal, "authorized source"):
            self.sync()


class SourceCheckout(unittest.TestCase):
    def test_resume_in_independent_process_and_stdio(self):
        with TemporaryDirectory() as temp:
            profile = ws.register(Path(temp).resolve() / "private")
            ws.update("sync", profile)
            cmd = [sys.executable, "-B", "-m", "maintainers.design.workspace_memory", "agents", str(profile)]
            first = subprocess.check_output(cmd + ["call", "resume"], input=b"{}", cwd=ws.ROOT)
            calls = [
                dict(id=1, method="initialize", params=dict(protocolVersion="2025-11-25")),
                dict(method="notifications/initialized"),
                dict(id=2, method="tools/call", params=dict(name="resume", arguments={})),
            ]
            wire = b"".join(json.dumps(dict(call, jsonrpc="2.0")).encode() + b"\n" for call in calls)
            output = subprocess.check_output(cmd + ["stdio"], input=wire, cwd=ws.ROOT)
            res = json.loads(first)
            self.assertEqual(res, json.loads(output.splitlines()[1])["result"]["structuredContent"])
            self.assertFalse(res["missing_sources"])
            self.assertFalse(res["result"]["missing_context"])
            rows = {row["id"]: row for row in res["result"]["records"]}
            self.assertIn("annotate one and return to an unfinished", rows["pending-question"]["fields"]["text"])
            refs = {row["id"] for row in res["result"]["related"]}
            self.assertTrue({"continuity-challenge", "continuity-lesson", "recovery-case", "recovery-lesson"} <= refs)
            service = ws.WorkspaceService(profile)
            for key, layer in (("continuity-challenge", "memory"), ("continuity-lesson", "learning")):
                row, = service.call("search", dict(id=key, layer=layer))["result"]
                if layer == "learning":
                    self.assertIn("continuity-challenge", row["fields"]["text"])
            self.assertLess(len(first), 12000)

    def test_clean_distribution_and_empty_collections(self):
        files = verified(ws.ROOT)
        self.assertTrue(all(not name.startswith("maintainers/") and name != "AGENTS.md"
                            and not name.endswith((".sqlite", "profile.json")) for name in files))
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            bundle, installed = root / "release.zip", root / "odgi"
            for script, target in (("package.py", bundle), ("install.py", installed)):
                subprocess.check_output([sys.executable, "-B", script, str(target)], cwd=ws.ROOT)
                with ZipFile(target) as archive:
                    self.assertFalse(any("maintainers/" in name or "workspace_memory" in name
                                         or "profile.json" in name or ".sqlite" in name
                                         for name in archive.namelist()))
            project = root / "project"
            project.mkdir()
            env = dict(os.environ, HOME=str(root))
            subprocess.check_output([str(installed), "create", "blank"], cwd=project, env=env)
            output = subprocess.check_output([str(installed), "--json", "dgf", "list"], cwd=project, env=env)
            layers = json.loads(output)["layers"]
            self.assertEqual(len(layers), 8)
            self.assertTrue(all(rows == [] for rows in layers.values()))


if __name__ == "__main__":
    unittest.main()
