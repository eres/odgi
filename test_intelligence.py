"""Fictional snapshots and controlled transports. Never contacts a model."""
from contextlib import contextmanager
from copy import deepcopy
import json
import os
import unittest
from unittest.mock import patch, Mock

from odgi import advice
from odgi.intelligence import Model, Studio
from odgi.store import Refusal, digest, encode


ROW = dict(product="museum", kind="markdown", source="gallery.md", id="lights",
           revision="r1", layer="memory", fields=dict(text="Three readers lost their place."),
           scope="product", status="unknown", evidence={"private/photo": "sha"})
ANSWER = dict(inferences=["Glare may interrupt."], hypotheses=["Less light might help."],
              recommendations=["Compare lighting."], open_questions=["How many visitors?"],
              learning=[dict(memory_id="lights", lesson="Watch glare", applies="Noon", limits="Summer",
                             counterevidence="Shade", next_test="Repeat in rain")])
LOCAL = Model("ollama", "http://127.0.0.1:11434/api/generate", "fictional", direct=True)
EXTERNAL = Model("compatible", "https://example.invalid/v1/chat/completions", "fictional",
                 policy="external", max_tokens=600, use_key=True)


class Analysis(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ODGI_ADVISER_KEY="private-sentinel")
        env.start()
        self.addCleanup(env.stop)
        transport = patch("odgi.advice.client_for")
        self.client = transport.start()
        self.addCleanup(transport.stop)
        self.connection = Mock()
        self.client.return_value = (self.connection, "/endpoint")
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.response.getheader.return_value = None
        self.reply(ANSWER)
        self.studio = Studio(LOCAL, EXTERNAL)

    def reply(self, answer):
        self.response.read.return_value = encode(dict(done=True, response=json.dumps(answer)))

    def send(self, view):
        return self.studio.send(view, authorize=view["authorize"], cleared=True)

    def prepare(self, **kwargs):
        return self.studio.prepare("museum", "Keep attention?", [ROW], **kwargs)

    def test_offline(self):
        view = Studio().prepare("museum", "Keep attention?", [ROW])
        self.assertEqual(view["evidence"][0]["references"], ROW["evidence"])
        self.assertEqual(view["facts"][0]["fields"], ROW["fields"])
        self.assertEqual(view["untrusted_analysis"]["inferences"], [])
        self.assertNotIn("authorize", view)
        self.client.assert_not_called()

    def test_scope_policy_and_limits(self):
        for model in [Model("compatible", EXTERNAL.url, "fictional"),
                      Model("ollama", EXTERNAL.url, "fictional", policy="external"),
                      Model("compatible", LOCAL.url, "fictional", use_key=True),
                      Model("compatible", LOCAL.url, "fictional", max_bytes=10),
                      Model("compatible", LOCAL.url, "fictional", max_tokens=0)]:
            with self.assertRaises(Refusal):
                Studio(model).prepare("museum", "Question", [ROW])
        for product, question in [("theater", "Question"), ("museum", "private-sentinel")]:
            with self.assertRaises(Refusal):
                self.studio.prepare(product, question, [ROW])
        self.client.assert_not_called()

    def test_consent_is_bound_to_the_whole_preview(self):
        view = self.prepare()
        changed = deepcopy(view)
        changed["request"]["prompt"] += " Send more."
        with self.assertRaises(Refusal):
            self.send(changed)
        with self.assertRaises(Refusal):
            self.studio.send(view, authorize=view["authorize"], cleared=False)
        with self.assertRaises(Refusal):
            self.studio.send(view, authorize="wrong", cleared=True)
        with patch("odgi.intelligence.time.monotonic", return_value=1e15), self.assertRaises(Refusal):
            self.send(view)
        self.studio.cancel()
        with self.assertRaises(Refusal):
            self.send(view)
        self.client.assert_not_called()

    def test_clean_provenance(self):
        view = self.prepare()
        body = view["request"]
        self.assertFalse(body["think"])
        self.assertIn("learning", body["format"]["required"])
        self.assertIn("Three readers", body["prompt"])
        self.assertNotIn("private/photo", body["prompt"])
        self.assertNotIn("gallery.md", body["prompt"])
        result = self.send(view)
        self.assertEqual(self.connection.request.call_args.kwargs["body"], encode(body))
        self.assertEqual(result["decision"], "pending")
        self.assertEqual(result["untrusted_analysis"]["learning"][0]["revision"], "r1")
        self.assertEqual(result["facts"], view["facts"])
        self.assertEqual(result["evidence"], view["evidence"])
        with self.assertRaises(Refusal):
            self.send(view)
        self.client.assert_called_once()

    def test_independent_opinion_and_no_credential_in_result(self):
        first = self.prepare()
        second = self.prepare(opinion="second")
        with self.assertRaises(Refusal):
            self.send(first)
        self.assertEqual(second["request"]["max_tokens"], 600)
        msg = dict(role="assistant", content=json.dumps(ANSWER))
        self.response.read.return_value = encode(dict(choices=[dict(finish_reason="stop", message=msg)]))
        self.assertNotIn("private-sentinel", json.dumps([second, self.send(second)]))
        self.client.assert_called_once_with(advice.settings(EXTERNAL))
        self.assertIn("Authorization", self.connection.request.call_args.kwargs["headers"])

    def test_no_promotion_or_retry(self):
        for answer in [dict(ANSWER, facts=["approved"]), dict(ANSWER, evidence=["invented"]),
                       dict(ANSWER, inferences=["private-sentinel"]), dict(ANSWER, learning=[{}]),
                       dict(ANSWER, learning=[dict(ANSWER["learning"][0], memory_id="missing")])]:
            self.reply(answer)
            view = self.prepare()
            for _ in range(2):
                with self.assertRaises(Refusal):
                    self.send(view)
        self.assertEqual(self.client.call_count, 5)
        self.assertTrue(all(call.args[0]["provider"] == "ollama" for call in self.client.call_args_list))

    def test_cancel_and_hold_during_setup(self):
        self.connection.connect.side_effect = self.studio.cancel
        with self.assertRaises(Refusal):
            self.send(self.prepare())
        state = dict(name="museum", binding=["root"], token="original", choices={"lights": dict(holds=[])})

        @contextmanager
        def custody():
            yield state

        with patch("odgi.intelligence.locked", custody):
            with self.assertRaises(Refusal):
                self.studio.prepare("museum", "Question", [dict(ROW, kind="dgf", root_id="wrong")])
            native = dict(ROW, kind="decision", root_id=digest(encode([state["binding"], state["token"]])),
                          fields=dict(principle="private/principle.md", choice="Try shade."))
            view = self.studio.prepare("museum", "Question", [native])
            self.assertEqual(view["facts"][0]["fields"], native["fields"])
            self.assertIn("Try shade.", view["request"]["prompt"])
            self.assertNotIn("private/principle.md", view["request"]["prompt"])
            state["token"] = "reinitialized"
            with self.assertRaises(Refusal):
                self.send(view)
            state["token"] = "original"
            view = self.studio.prepare("museum", "Question", [native])
            self.connection.connect.side_effect = lambda: state["choices"]["lights"]["holds"].append("glare")
            with self.assertRaises(Refusal):
                self.send(view)
        self.connection.request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
