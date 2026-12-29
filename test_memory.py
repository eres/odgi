"""Offline retrieval checks and a small deterministic relevance benchmark."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from time import perf_counter
import unittest
from unittest.mock import patch

from odgi.memory import Memory
from odgi.store import Refusal, digest, locked, save


def benchmark(directory):
    documents = {
        "catalog": "Conservar el índice visible durante la búsqueda",
        "guide": "Mostrar el índice al volver",
        "case": "Keyboard navigation preserved the selection",
        "note": "Voice navigation needs further testing",
        "unrelated": "A green button",
    }
    cases = {
        "indice": {"catalog", "guide"}, "índice BUSQUEDA": {"catalog"},
        "navigation": {"note", "case"}, "keyboard selection": {"case"}, "font": set(),
    }
    paths = []
    for key, text in documents.items():
        p = directory / (key + ".md")
        p.write_text(text, encoding="utf-8")
        paths.append(p)
    with Memory(directory / "benchmark.db") as m:
        m.sync("gallery", paths)
        start = perf_counter()
        actual = {q: {r["id"] for r in m.search("gallery", q)} for q in cases}
        return dict(correct=sum(actual[q] == cases[q] for q in cases), total=len(cases),
                    fts5=m.fts, seconds=perf_counter() - start)


class Retrieval(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.path = self.home / "index.db"
        self.source = self.home / "guide.md"
        self.source.write_text("Keep the title")
        self.m = Memory(self.path)
        self.addCleanup(self.m.close)

    def test_benchmark(self):
        result = benchmark(self.home)
        self.assertEqual(result["correct"], result["total"])

    def test_without_fts5_and_literal_language_boundary(self):
        class NoFTS(sqlite3.Connection):
            def execute(self, sql, *args):
                if sql.startswith("CREATE VIRTUAL TABLE"):
                    raise sqlite3.OperationalError("no such module: fts5")
                return super().execute(sql, *args)

        connect = sqlite3.connect
        with patch("sqlite3.connect", side_effect=lambda *a, **kw: connect(*a, factory=NoFTS, **kw)):
            result = benchmark(self.home)
        self.assertFalse(result["fts5"])
        self.assertEqual(result["correct"], 5)
        with Memory(self.home / "benchmark.db", readonly=True) as reader:
            self.assertEqual(len(reader.search("gallery", "navigation")), 2)
            self.assertFalse(reader.search("gallery", "navegación"))

    def test_incremental_and_scoped(self):
        spec = dict(path=self.source, layer="principles", scope="global", date="2026-12-02")
        self.m.sync("one", [spec])
        self.m.sync("two", [self.source])
        self.assertEqual(self.m.sync("one", [spec])["unchanged"], 1)
        row, = self.m.search("one", "TITLE", scope="global", layer="principles",
                             since="2026-12-01", until="2026-12-02", status="reference")
        self.assertEqual(row["revision"], digest(self.source.read_bytes()))
        self.assertFalse(self.m.search("one", since="2026-12-03"))
        self.assertFalse(self.m.search("two", until="2026-12-03"))
        self.assertFalse(self.m.search("one", 'title" OR *'))
        self.source.write_text("Keep the focus")
        self.assertEqual(self.m.sync("one", [spec])["changed"], ["guide"])
        self.assertFalse(self.m.search("one", "title"))
        self.assertEqual(self.m.sync("one", [spec], rebuild=True)["changed"], ["guide"])
        self.source.unlink()
        self.assertEqual(self.m.sync("one", [spec])["removed"], ["guide"])
        self.assertFalse(self.m.search("one", history=True))
        with Memory(self.path, readonly=True) as reader:
            self.assertEqual(len(reader.search("two", "title")), 1)
            with self.assertRaises(sqlite3.OperationalError):
                reader.sync("two", [])

    def test_scan_fallback_budget_and_integrity(self):
        self.m.fts = False
        self.m.sync("one", [self.source])
        self.assertEqual(self.m.search("one", "Title")[0]["id"], "guide")
        self.assertFalse(self.m.search("one", "missing"))
        with self.assertRaises(Refusal):
            self.m.search("one", max_bytes=1)
        self.m.db.execute("UPDATE documents SET product='two'")
        with self.assertRaises(Refusal):
            self.m.search("two")

    def test_history_and_failures(self):
        older = self.home / "original.md"
        older.write_text("Old title")
        self.m.sync("one", [dict(path=self.source, history=[older])])
        self.assertFalse(self.m.search("one", "old"))
        alias = self.home / "alias.md"
        alias.symlink_to(older)
        for invalid in ([alias], [older, older]):
            with self.assertRaises(Refusal):
                self.m.sync("one", invalid)
        self.assertEqual([r["current"] for r in self.m.search("one", id="guide", history=True)], [True, False])
        self.path.chmod(0o644)
        with self.assertRaises(Refusal):
            Memory(self.path)

    def test_native(self):
        root = self.home / "project"
        root.mkdir()
        (root / "purpose").write_text("Access")
        old = Path.cwd()
        self.addCleanup(os.chdir, old)
        code = "import sys;sys.path.insert(0,sys.argv.pop(1));from odgi.project import main;main()"

        def cli(*args, data=None):
            text = subprocess.check_output([sys.executable, "-IB", "-c", code, str(old), "--json", *args],
                                           input=json.dumps(data), text=True)
            return json.loads(text)

        with patch.dict(os.environ, HOME=str(self.home)):
            os.chdir(root)
            cli("create", "garden")
            cli("decision", "add", "door", "purpose", "Keep open", "Access")
            with locked() as state:
                # A principle proposal can retain draft guideline notes in custody.
                state["foundation"] = dict(records=[dict(id="door", kind="principle", parent="",
                    hash=digest(b"Access"), notes=dict(text="Keep open", reason="Access",
                                                       guide="Unpublished draft", future="Unknown note"))])
                save(state)
            cli("decision", "challenge", "door", "Heavy rain")
            case = dict(id="gate", layer="memory", decision="door", files=["purpose"],
                        fields=dict(question="Open?", alternatives="Cover or close", rationale="Access",
                                    outcome="Unknown"))
            first = cli("dgf", "put", data=case)
            cli("dgf", "put", data=dict(id="lesson", layer="learning", links=["gate"], conflicts=["gate"],
                fields=dict(lesson="Cover", applies="Rain", limits="Cost", counterevidence="Wind", next_test="Trial")))
            cli("dgf", "put", data=dict(case, previous=first["revision"]))
            with self.assertRaises(Refusal):
                self.m.sync("other", [], native=True)
            (root / "purpose").unlink()
            self.m.sync("garden", [], native=True)
            decision, = self.m.search("garden", objections=True)
            self.assertEqual(decision["holds"], ["Heavy rain"])
            self.assertEqual(decision["fields"]["notes"], dict(text="Keep open", reason="Access"))
            self.assertFalse(self.m.search("garden", "Unpublished"))
            self.assertEqual(decision["dependents"], ["gate"])
            self.assertEqual(self.m.search("garden", conflicts=True)[0]["id"], "lesson")
            current, original = self.m.search("garden", id="gate", history=True)
            self.assertEqual(original["revision"], first["revision"])
            self.assertEqual(current["dependents"], ["lesson"])
            self.assertIn("evidence_changed", current["review"])
            self.assertIn("decision_pending", current["review"])
            # Include the marker so reuse of a path and inode cannot alias a new project.
            with locked() as state:
                from odgi.store import encode
                self.assertEqual(decision["root_id"], digest(encode([state["binding"], state["token"]])))
            second = self.home / "second"
            second.mkdir()
            os.chdir(second)
            cli("create", "garden")
            with self.assertRaises(Refusal):
                self.m.sync("garden", [], native=True, rebuild=True)
            self.assertEqual(self.m.search("garden", id="gate"), [current])


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(benchmark(Path(tmp).resolve())))
    else:
        unittest.main()
