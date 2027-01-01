import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from odgi.initiatives import Library, refs
from odgi.store import Refusal, digest, encode


class Initiatives(unittest.TestCase):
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
        self.source = self.folder / "principles.md"
        self.source.write_text("Quiet.")
        self.lib = Library([self.folder])
        self.addCleanup(self.lib.close)
        self.product = self.call("product", name="Garden", folder=0, files=["principles.md"])

    def call(self, action, **params):
        return self.lib.call(dict(action=action, **params))

    def child(self, name="Path"):
        return self.call("initiative", name=name, type="Other", at=self.product["at"])

    def test_pins_and_minimal_brief(self):
        self.assertEqual(list(self.folder.iterdir()), [self.source])
        brief = self.child()["work"]["briefs"][0]
        self.assertEqual(brief["governance"], refs(self.product["pins"]))
        self.assertFalse(brief["intent"])
        self.assertEqual(self.call("source", **brief["governance"][0])["text"], "Quiet.")
        self.source.write_text("Changed")
        with self.assertRaises(Refusal):
            self.call("source", **brief["governance"][0])
        with self.assertRaises(Refusal):
            self.call("product", name="Duplicate", folder=0)
        with self.assertRaises(Refusal):
            self.call("product", name="Secret", folder=-1)

    def test_cross_product_grant_and_revocation(self):
        target = self.child()["at"]
        config = self.lib.home / "links.json"
        pin = dict(root=str(self.folder), source=self.source.name, id="other", scope="related",
                   revision=digest(self.source.read_bytes()), status="reference")
        config.write_bytes(encode({target[0]: {target[1]: [pin]}}))
        query = refs([pin])[0]
        self.assertEqual(self.call("source", at=target, **query)["text"], "Quiet.")
        sibling = self.child("Pond")["at"]
        for other in (sibling, self.product["at"], self.call("product", name="Harbor")["at"]):
            with self.assertRaises(Refusal):
                self.call("source", at=other, **query)
        config.unlink()
        with self.assertRaises(Refusal):
            self.call("source", at=target, **query)

    def test_drafts_survive_stale_writes_and_restart(self):
        at = self.child()["at"]
        args = dict(at=at, version=0, slot="idea", text="Unfinished", view=[1, 4, 0, "backward"])
        self.call("draft", **args)
        with self.assertRaises(Refusal):
            self.call("draft", **args)
        self.assertFalse(self.child("Pond")["work"]["drafts"])
        library = Library()
        self.addCleanup(library.close)
        self.assertEqual(library.call(dict(action="open", at=at))["work"]["drafts"]["idea"]["view"], args["view"])
        self.assertEqual(self.lib.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.lib.home.stat().st_mode & 0o777, 0o700)

    def test_authority_and_global_mode(self):
        key, _ = self.product["at"]
        packet = dict(origin="studio", target=key, id="access", layer="guidelines", revision="r1",
                      choice="Review access", fields=dict(task="Read", behavior="Keep focus", exception="None"))
        with self.assertRaises(Refusal):
            self.call("reference", packet=packet, confirm=False)
        with self.assertRaises(Refusal):
            self.call("reference", packet=dict(packet, target="foreign"), confirm=True)
        self.call("reference", packet=packet, confirm=True)
        child = self.child()
        self.assertEqual(child["pins"][-1]["scope"], "global")
        self.assertEqual(child["pins"][-1]["mode"], "reference")
        with self.assertRaises(Refusal):
            self.call("reference", packet=packet, confirm=True)
        self.call("brief", version=0, field="exceptions", text="Propose another order")
        self.assertEqual(self.call("open", at=self.product["at"])["pins"], child["pins"])

    def test_learning_stays_local(self):
        child = self.child()
        work = self.call("learning", version=0, target="global", fields=dict(
            lesson="Keep context", applies="Review", limits="One observation",
            counterevidence="Narrow layout unknown", next_test="Try zoom"))["work"]
        case = work["proposals"][0]
        self.assertEqual(case["status"], "pending")
        self.assertEqual(case["memory"]["revision"], digest(encode(child["work"]["briefs"][0])))
        parent = self.call("open", at=self.product["at"])
        self.assertNotIn("proposals", parent["work"])
        self.assertEqual(parent["pins"], child["pins"])

    def test_annotation_revision_and_unknown_schema(self):
        self.child()
        work = self.call("artifact", version=0, name="Page", text="Welcome")["work"]
        key = next(iter(work["artifacts"]))
        with self.assertRaises(Refusal):
            self.call("annotate", id=key, version=1, index=0, revision="old", text="Note", quote="")
        db = json.loads(self.lib.path.read_bytes())
        db["schema"] = 99
        self.lib.path.write_bytes(encode(db))
        with self.assertRaises(Refusal):
            self.call("open")
        self.assertEqual(json.loads(self.lib.path.read_bytes()), db)


if __name__ == "__main__":
    unittest.main()
