"""Fictional dispositions and decisions recorded by a single test account."""
import unittest

from test_project import Installed


class Renewal(Installed):
    def record(self, op, code=0):
        self.call("decision", op, "door", "Fictional Kit checked consent and repairs",
                  "--reviewed", "--at", self.revision(), code=code)

    def setUp(self):
        super().setUp()
        self.setup_choice()
        self.call("decision", "challenge", "door", "Missing route")
        self.record("resolve")

    def test_default_then_opt_in(self):
        self.call("decision", "revise", "door", "Sign in", "Account required")
        self.commit()
        self.call("review-policy", "--require-renewal")
        self.call("export", "door", "reader", "study", code=3)
        self.record("renew")
        self.call("export", "door", "reader", "study")
        self.record("renew", 3)

    def test_missing_and_alias(self):
        self.call("review-policy", "--require-renewal")
        self.commit()
        rule = self.cwd / "Our rule.md"
        rule.unlink()
        self.record("renew", 3)
        self.call("export", "door", "reader", "study", code=3)
        rule.write_text("Another rule")
        self.call("decision", "add", "copy", rule.name, "Public", "No account")
        rev = self.result("decision", "show", "copy")["revision"]
        self.call("decision", "commit", "copy", "--confirm", "--at", rev, code=3)
        self.record("renew")
        self.call("export", "door", "reader", "study")

    def test_changed_inputs(self):
        self.call("review-policy", "--require-renewal")
        self.call("decision", "add", "other", "Our rule.md", "Other", "Independent")
        self.assertFalse(self.result("decision", "show", "door")["renewal_required"])

        def blocked():
            self.commit(3)
            self.assertTrue(self.result("status")["decisions"]["door"]["renewal_required"])
            self.record("renew")

        self.call("decision", "revise", "door", "Browse", "No account")
        blocked()
        self.call("decision", "revise", "door", "Browse", "Another reason")
        blocked()
        (self.cwd / "Our rule.md").write_text("Revised rule")
        blocked()
        (self.cwd / "notes").write_text("First observation")
        self.call("evidence", "add", "door", "notes")
        blocked()
        (self.cwd / "notes").write_text("Second observation")
        self.call("evidence", "add", "door", "notes")
        blocked()
        (self.cwd / "result").write_text("ok")
        self.call("check", "--set", "result", "ok")
        blocked()
        (self.cwd / "result").write_text("ok\n")
        blocked()
        self.commit()
        events = self.result("history")
        self.assertEqual(sum(e["action"] == "renew" for e in events), 7)
        self.assertEqual(events[2]["resolved"], ["Missing route"])


if __name__ == "__main__":
    unittest.main()
