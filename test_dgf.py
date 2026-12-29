"""Installed Base DGF workflows, using fictional projects only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from install import install


class Practice(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.app = self.home / "odgi"
        install(self.app)
        self.project("studio")

    def project(self, name):
        self.root = self.home / name
        self.root.mkdir()
        self.cli("create", name)

    def cli(self, *args, data=None, fail=False):
        res = subprocess.run([str(self.app), "--json", *args], cwd=self.root,
                             env=dict(os.environ, HOME=str(self.home)), capture_output=True,
                             input=json.dumps(data), text=True)
        self.assertEqual(res.returncode, 3 if fail else 0, res.stderr)
        if not fail:
            return json.loads(res.stdout)

    def test_layers(self):
        self.cli("dgf", "init", "product", "Example")
        schema = self.cli("dgf", "schema")["layers"]
        self.assertEqual(len(schema), 8)
        (self.root / "source").write_text("first")
        for layer, fields in schema.items():
            item = dict(id=layer, layer=layer, fields={k:"Example" for k in fields})
            if layer == "memory":
                item.update(files=["source"])
            if layer == "learning":
                self.cli("dgf", "put", data=item, fail=True)
                item.update(links=["memory"])
            self.cli("dgf", "put", data=item)
        self.assertFalse(self.cli("dgf", "check")["review"])
        (self.root / "source").write_text("second")
        self.assertEqual(set(self.cli("dgf", "check")["review"]), {"memory", "learning"})
        self.cli("dgf", "put", data=item, fail=True)
        item["previous"] = self.cli("dgf", "history", "learning")[0]["revision"]
        self.cli("dgf", "put", data=item)
        self.assertEqual(len(self.cli("dgf", "history", "learning")), 2)
        self.assertTrue(self.cli("dgf", "list", "--search", "example")["layers"]["memory"])
        self.project("separate")
        self.assertFalse(any(self.cli("dgf", "list")["layers"].values()))

    def test_reopen_and_missing_evidence(self):
        self.cli("dgf", "init", "product", "First")
        self.assertFalse(any(self.cli("dgf", "list")["layers"].values()))
        source = self.root / "source"
        source.write_text("one")
        item = dict(id="rule", layer="principles", files=["source"],
                    fields=dict(intent="Find", affected="Readers", tradeoff="Space"))
        first = self.cli("dgf", "put", data=item)
        self.cli("dgf", "put", data=dict(item, id="related", links=["rule"], files=[]))
        self.cli("dgf", "init", "product", "Second", "--rename")
        self.assertEqual(self.cli("dgf", "list")["name"], "Second")
        source.unlink()
        self.assertEqual(self.cli("dgf", "check")["review"],
                         {"rule": ["evidence_changed"], "related": ["review_dependencies"]})
        source.write_text("two")
        item["previous"] = first["revision"]
        second = self.cli("dgf", "put", data=item)
        self.cli("dgf", "put", data=item, fail=True)
        self.assertEqual(self.cli("dgf", "history", "rule"), [first, second])
        self.assertEqual(self.cli("dgf", "check")["review"], {"related": ["review_revision:rule"]})

    def test_changed_before_link(self):
        purpose = self.root / "purpose"
        purpose.write_text("original")
        result = self.cli("decision", "add", "link", "purpose", "Keep", "Reviewed")
        self.cli("decision", "commit", "link", "--confirm", "--at", result["revision"])
        journal = self.cli("history")
        purpose.write_text("revised")
        self.cli("dgf", "put", data=dict(id="rule", layer="principles", decision="link",
                    fields=dict(intent="Find", affected="Readers", tradeoff="Space")))
        self.assertEqual(self.cli("dgf", "check")["review"], {"rule": ["decision_changed"]})
        self.assertEqual(self.cli("history"), journal)

    def test_scope(self):
        self.cli("dgf", "init", "global", "Studio")
        fields = dict(intent="Trace", affected="Team", tradeoff="Effort")
        (self.root / "criterion").write_text(json.dumps(fields, sort_keys=True, separators=(",", ":")))
        (self.root / "purpose").write_text("Purpose")
        self.cli("decision", "add", "link", "purpose", "Trace the source", "Explain change")
        result = self.cli("evidence", "add", "link", "criterion")
        self.cli("decision", "commit", "link", "--confirm", "--at", result["revision"])
        self.cli("dgf", "put", data=dict(id="trace", layer="principles", fields=fields,
                                         files=["criterion"], decision="link"))
        share = ("dgf", "share", "trace", "book", "--confirm")
        packet = self.cli(*share)
        (self.root / "criterion").write_text("changed")
        self.cli(*share, fail=True)
        self.project("book")
        adopt = ("dgf", "adopt", "mandate", "--confirm")
        self.cli(*adopt, data=packet)
        self.cli(*adopt, data=packet, fail=True)
        self.cli("dgf", "put", data=dict(id="idea", layer="principles", fields=fields, conflicts=["trace"]))
        self.assertEqual(self.cli("dgf", "check")["review"]["idea"], ["conflict:trace"])
        prior = self.cli("dgf", "history", "idea")[0]
        self.cli("dgf", "put", data=dict(id="idea", layer="principles", fields=fields,
                                         previous=prior["revision"]), fail=True)
        self.project("other")
        self.cli(*adopt, data=packet, fail=True)


if __name__ == "__main__":
    unittest.main()
