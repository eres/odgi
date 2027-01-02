"""Synthetic workspace accounts and transports only."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock

from odgi import classification as c, providers as p, routing as r, store
from odgi.initiatives import Library

LOCAL = dict(provider="ollama", id="garden:1", digest="local", efforts=["off", "on"],
             tier=1, vision=False, rates=[0, 0])
FAKE = "fictional-test-credential"


def response(name="gpt-5.4-mini"):
    return dict(model=name, status="completed", output=[dict(type="message", role="assistant",
                content=[dict(type="output_text", text="Garden suggestion")])],
                usage=dict(input_tokens=80, output_tokens=20))


class Transport(unittest.TestCase):
    def test_status_and_secret_echo(self):
        for status, raw, expected in [(401, b"", "auth"), (403, b"", "permissions"),
                                      (401, b'{"error":{"code":"missing_scope"}}', "permissions"),
                                      (429, b"", "rate"), (503, b"", "unavailable"),
                                      (429, b'{"error":{"code":"insufficient_quota"}}', "budget"),
                                      (402, b"", "budget"), (200, b"{", "catalog_error")]:
            client = Mock()
            client.getresponse.return_value.status = status
            client.getresponse.return_value.read.return_value = raw
            with patch.object(p.advice, "client_for", return_value=(client, "/")), self.assertRaises(p.Failure) as e:
                p.request("openai", "/v1/models", key=FAKE)
            self.assertEqual(e.exception.status, expected)
            client.close.assert_called_once()
        client.getresponse.return_value.status = 200
        client.getresponse.return_value.read.return_value = store.encode(dict(debug=FAKE))
        with patch.object(p.advice, "client_for", return_value=(client, "/")), self.assertRaises(store.Refusal):
            p.request("openai", "/v1/models", key=FAKE)
        with patch.object(p.sys, "platform", "linux"), self.assertRaises(p.Failure):
            p.credential("openai")

    def test_authenticated_catalog_and_responses(self):
        for provider, prefix in (("vercel", "openai/"), ("openai", "")):
            name = prefix+"gpt-5.4-mini"
            data = dict(data=[dict(id=name), dict(id="unreviewed")])
            values = ([dict(balance="2.00")] if prefix else []) + [data, response(name)]
            with patch.object(p, "request", side_effect=values) as request:
                model, = p.discover(provider, FAKE)
                answer, counts = p.generate(model, "Only this", 400, "low", FAKE)
            self.assertEqual(counts, dict(input=80, output=20))
            self.assertEqual(answer, "Garden suggestion")
            destination, path, body, key = request.call_args.args
            self.assertEqual((destination, path, key), (provider, "/v1/responses", FAKE))
            self.assertEqual(body["input"], "Only this")
            self.assertFalse(body["store"])
            self.assertEqual(body["reasoning"], {"effort": "low"})
            self.assertEqual(body["max_output_tokens"], 400)
            if prefix:
                self.assertEqual(request.call_args_list[0].args[1], "/v1/credits")
                self.assertEqual(body["providerOptions"]["gateway"]["only"], ["openai"])
                self.assertIsNone(r.estimate(model, counts))
            else:
                self.assertAlmostEqual(r.estimate(model, counts), .00015)
        with patch.object(p, "request", return_value=response("unreviewed")), self.assertRaises(p.Failure):
            p.generate(model, "text", 200, key=FAKE)

    def test_gateway_can_authenticate_with_empty_balance(self):
        checks = {}
        with patch.object(p, "request", side_effect=[dict(balance=0), dict(data=[dict(id="openai/gpt-5.4")])]):
            model, = p.discover("vercel", FAKE, checks=checks)
        self.assertEqual(model["id"], "openai/gpt-5.4")
        self.assertEqual(checks, dict(authentication="verified", consumption="budget"))

    def test_local_discovery_and_digest(self):
        tags = dict(models=[dict(name="garden:1", digest="local"),
                            dict(name="hosted", digest="remote", remote_host="remote")])
        info = dict(capabilities=["completion"], thinking=dict(values=[True, False]))
        with patch.object(p, "request", side_effect=[tags, info]):
            self.assertEqual(p.discover("ollama"), [LOCAL])
        with patch.object(p, "request", side_effect=[tags, dict(info, remote_model="cloud")]):
            self.assertFalse(p.discover("ollama"))
        with patch.object(p, "request", side_effect=[tags, info]), self.assertRaises(p.Failure):
            p.generate(dict(LOCAL, digest="changed"), "private", 200)

    def test_classifier_schema(self):
        hint = dict(task_type="translation", confidence=.9, complexity="simple",
                    required_capabilities=["text"], suggested_reasoning_effort="low", needs_clarification=False)
        self.assertEqual(c.validate(json.dumps(hint)), hint)
        for bad in (dict(allow=True), dict(task_type="send"), dict(confidence=True),
                    dict(needs_clarification=1), dict(required_capabilities=["internet"])):
            with self.assertRaises(store.Refusal):
                c.validate(json.dumps(dict(hint, **bad)))
        self.assertEqual(c.rules("Resume esto: el jardín abre mañana."), "summarization")


class Routing(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve()
        self.mock(patch.dict(os.environ, HOME=str(home)))
        self.addCleanup(os.umask, os.umask(0o077))
        self.lib = Library()
        self.addCleanup(self.lib.close)
        self.at = self.lib.call(dict(action="product", name="Garden"))["at"]
        self.root = self.at
        self.router = r.Router(self.lib, [])
        self.key = self.mock(patch.object(p, "credential", return_value=FAKE))
        self.discover = self.mock(patch.object(p, "discover", side_effect=self.catalog))
        self.send = self.mock(patch.object(p, "generate", return_value=("Suggestion", dict(input=5, output=6))))
        self.classify = self.mock(patch.object(c, "classify", side_effect=ValueError))
        self.rev = 0

    def mock(self, obj):
        self.addCleanup(obj.stop)
        return obj.start()

    def catalog(self, provider, *args, checks=None, origin=None):
        if provider == "ollama":
            return [dict(LOCAL, origin=origin)] if origin else [LOCAL]
        if checks is not None:
            checks["authentication"] = "verified"
        prefix = "openai/" if provider == "vercel" else ""
        return p.catalog.resolve(provider, [{"id": prefix + name} for name in ("gpt-5.4-mini", "gpt-5.4", "gpt-5.5")],
                                 p.catalog.load(), {})

    def call(self, action="info", **args):
        result = self.router.call(dict(at=self.at, action=action, revision=self.rev, **args))
        self.rev = result.get("revision", self.rev)
        return result

    def allow(self, privacy="approved", daily=2):
        prefs = dict(r.defaults(True), privacy=privacy, daily=daily, approved=["openai"], billing="openai")
        return self.call("preferences", prefs=prefs)

    def question(self, text, mode="auto", **extra):
        version = self.lib.call(dict(action="open", at=self.at))["work"]["version"]
        self.lib.call(dict(action="draft", version=version, slot="idea", text=text, view=[0, 0, 0, "none"]))
        self.lib.call(dict(action="send", version=version+1))
        self.version = version+2
        return self.call("route", version=self.version, mode=mode, **extra)

    def test_empty_install_and_memory(self):
        self.assertEqual(self.call()["prefs"]["mode"], "native")
        self.assertTrue(self.question("My thought", "native")["note"])
        self.at = self.lib.call(dict(action="initiative", name="Path", type="Other", intent="Walk"))["at"]
        self.lib.call(dict(action="remember", text="Keep drafts local", version=0))
        msg = self.question("¿Qué acordamos?")["work"]["messages"][-1]
        self.assertIn("Walk", msg["text"])
        self.assertIn("Keep drafts local", msg["text"])
        self.assertEqual(msg["author"], "native")
        self.assertEqual(self.question("Abre el Brief")["view"], "brief")
        self.send.assert_not_called()
        self.discover.assert_not_called()

    def test_onboarding_update_restart_and_disconnect(self):
        keys = {}

        def vault(_, account, action="get", value=None):
            if action == "set":
                keys[account] = value
            elif action == "remove":
                keys.pop(account, None)
            else:
                return keys.get(account)

        self.mock(patch.object(r.credentials.Vault, "access", vault))
        for provider in ("openai", "vercel"):
            state = self.call("connect", provider=provider, credential=FAKE)
            self.assertEqual(state["providers"][provider]["status"], "verified")
            self.assertNotIn(FAKE, json.dumps(state))
            self.assertFalse(state["effective"]["approved"])
        self.allow()
        self.discover.side_effect = p.Failure("auth")
        state = self.call("connect", provider="openai", credential="fictional-invalid-candidate")
        self.assertEqual(state["operation"], "auth")
        self.assertEqual(state["providers"]["openai"]["status"], "verified")
        self.assertEqual(keys[p.KEYS["openai"]], FAKE)
        self.discover.side_effect = self.catalog
        self.assertFalse(self.call("connect", provider="openai", credential="fictional-replacement")
                         ["effective"]["approved"])
        self.router = r.Router(self.lib, [])
        self.assertTrue(all(self.call()["providers"][provider]["status"] == "verified"
                            for provider in ("openai", "vercel")))
        self.key.assert_not_called()
        self.assertNotIn("fictional-replacement", self.router.path.read_text())
        for provider in ("openai", "vercel"):
            self.assertFalse(self.call("disconnect", provider=provider)["providers"][provider]["enabled"])
        self.assertFalse(keys)
        self.send.assert_not_called()

    def test_ollama_detect_alternate_and_disconnect(self):
        origin = "http://127.0.0.1:11555"
        self.router = r.Router(self.lib, [], [origin])
        state = self.call(detect=True)
        self.assertEqual(state["providers"]["ollama"]["status"], "detected")
        self.assertFalse(state["providers"]["ollama"]["enabled"])
        with self.assertRaises(store.Refusal):
            self.call("verify", provider="ollama", origin="https://example.invalid")
        state = self.call("verify", provider="ollama", origin=origin)
        self.assertEqual(state["providers"]["ollama"]["models"][0]["origin"], origin)
        self.router = r.Router(self.lib, [], [origin])
        self.assertEqual(self.call()["ollama"]["origin"], origin)
        self.call("disconnect", provider="ollama")
        self.router = r.Router(self.lib, [], [origin])
        self.assertEqual(self.call(detect=True)["providers"]["ollama"]["status"], "none")

    def link_chatgpt(self, models):
        def finish(_, config):
            config["active"] = "fixture"
            return "fixture"

        self.mock(patch.object(r.chatgpt.Session, "finish", side_effect=finish))
        self.mock(patch.object(r.chatgpt.Session, "access", return_value=FAKE))
        self.mock(patch.object(r.chatgpt, "model_catalog", return_value=models))
        self.assertEqual(self.router.finish_chatgpt({}), "connected")
        return self.call()

    def test_chatgpt_preview_and_limits_never_route_to_api(self):
        self.call("verify", provider="openai")
        self.call("verify", provider="vercel")
        model = dict(provider="chatgpt", id="fixture", rank={}, efforts=[], vision=False)
        state = self.link_chatgpt([model])
        consume = self.mock(patch.object(r.chatgpt, "generate", side_effect=p.Failure("plan_limit")))
        self.assertEqual(state["providers"]["chatgpt"]["status"], "verified")
        self.assertFalse(state["effective"]["approved"])
        self.call("preferences", prefs=dict(r.defaults(False), mode="auto", privacy="approved", daily=3,
                                            approved=["chatgpt", "openai", "vercel"]))
        preview = self.question("Write a design brief")["preview"]
        self.assertEqual(preview["provider"], "chatgpt")
        self.assertEqual(preview["consumption"], "plan")
        self.assertNotIn("rates", preview)
        self.assertEqual(preview["text"], "Write a design brief")
        consume.assert_not_called()
        with self.assertRaisesRegex(store.Refusal, "Límite del plan"):
            self.call("release", version=self.version, mode="auto", ticket=preview["ticket"])
        self.router = r.Router(self.lib, [])
        self.assertEqual(self.call()["providers"]["chatgpt"]["status"], "plan_limit")
        self.assertNotIn("preview", self.question("Write another design brief"))
        self.send.assert_not_called()
        consume.assert_called_once_with(FAKE, "fixture", "Write a design brief", 1024)

    def test_api_is_an_explicit_single_route_and_legacy_api_is_held_local(self):
        self.call("verify", provider="openai")
        self.call("verify", provider="vercel")
        prefs = dict(r.defaults(False), mode="auto", privacy="approved", daily=5, approved=["openai", "vercel"])
        self.assertEqual(self.call("preferences", prefs=prefs)["effective"]["billing"], "chatgpt")
        self.question("Write a design brief")
        self.send.assert_not_called()
        self.assertEqual(self.call("preferences", prefs=dict(prefs, billing="api"))["effective"]["billing"], "local")
        self.question("Write another design brief")
        self.send.assert_not_called()
        self.call("preferences", prefs=dict(prefs, billing="vercel"))
        with self.assertRaisesRegex(store.Refusal, "Cambió la vía de consumo"):
            self.question("Write a design brief", billing="chatgpt")
        self.send.assert_not_called()
        answer = self.question("Write a design brief")["work"]["messages"][-1]["route"]
        self.assertEqual((answer["provider"], answer["consumption"]), ("vercel", "api"))
        self.call("disconnect", provider="vercel")
        self.question("Write a design brief")
        self.send.assert_called_once()
        answer = self.question("Write a design brief", "manual", manual=["openai", "gpt-5.4"])
        self.assertEqual(answer["work"]["messages"][-1]["route"]["provider"], "openai")

    def test_favorites_group_billing_variants_and_preserve_exact_picks(self):
        self.call("verify", provider="openai")
        self.call("verify", provider="vercel")
        self.call("verify", provider="ollama")
        names = ["gpt-5.4", *(f"fixture-{i}" for i in range(9))]
        state = self.link_chatgpt([dict(provider="chatgpt", id=name, efforts=[], rank={}) for name in names])
        favorites = state["favorites"]
        self.assertEqual(favorites["minimum"], 5)
        self.assertEqual(len(favorites["suggested"]), 5)
        shared, = [group for group in favorites["groups"] if len(group) == 3]
        self.assertEqual([m["provider"] for m in shared], ["chatgpt", "openai", "vercel"])
        choices = [["vercel", "openai/gpt-5.4"], *[["chatgpt", name] for name in names[1:5]]]
        with self.assertRaisesRegex(store.Refusal, "un proveedor"):
            self.call("favorites", models=choices + [["chatgpt", "gpt-5.4"]])
        with self.assertRaisesRegex(store.Refusal, "entre 5 y 10"):
            self.call("favorites", models=choices[:4])
        with self.assertRaisesRegex(store.Refusal, "entre 5 y 10"):
            self.call("favorites", models=choices + choices + [["ollama", LOCAL["id"]]])
        self.assertEqual(self.call("favorites", models=choices)["favorites"]["saved"], choices)
        self.router = r.Router(self.lib, [])
        self.assertEqual(self.call()["favorites"]["saved"], choices)
        state = self.call("disconnect", provider="vercel")
        self.assertEqual(state["favorites"]["saved"], choices)
        self.assertTrue(any(m["provider"] == "vercel" and not m["available"]
                            for group in state["favorites"]["groups"] for m in group))
        self.send.assert_not_called()

    def test_small_catalog_allows_fewer_favorites(self):
        state = self.call("verify", provider="ollama")
        self.assertEqual(state["favorites"]["minimum"], 1)
        self.assertEqual(self.call("favorites", models=[["ollama", LOCAL["id"]]])["favorites"]["saved"],
                         [["ollama", LOCAL["id"]]])

    def test_preview_scope_single_use_and_cost(self):
        self.call("verify", provider="openai")
        self.allow("ask", 1)
        self.question("Never include this", "native")
        preview = self.question("Write only this")["preview"]
        self.assertEqual(preview["text"], "Write only this")
        self.send.assert_not_called()
        args = dict(version=self.version, mode="auto", ticket=preview["ticket"])
        msg = self.call("release", **args)["work"]["messages"][-1]
        self.assertEqual(self.send.call_args.args[1], preview["text"])
        self.assertGreater(msg["route"]["usd"], 0)
        with self.assertRaises(store.Refusal):
            self.call("release", **args)
        self.question("Write again")
        self.assertEqual(self.call()["remaining"], 0)
        self.send.assert_called_once()
        self.router = r.Router(self.lib, [])
        state = self.call()
        self.assertEqual(state["prefs"]["privacy"], "ask")
        self.assertEqual(state["remaining"], 0)
        self.assertNotIn(FAKE, json.dumps(state))
        for path in [self.lib.path, self.router.path]:
            self.assertNotIn(FAKE, path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("Write only this", self.router.path.read_text())

    def test_cancel_expiry_and_scope_of_preview(self):
        self.call("verify", provider="openai")
        self.allow("ask")
        for case in ("cancel", "expired", "wrong_context"):
            ticket = self.question("Write a note")["preview"]["ticket"]
            if case == "cancel":
                self.call("cancelPreview", ticket=ticket)
            elif case == "expired":
                self.router.pending[ticket]["expires"] = 0
            else:
                self.router.pending[ticket]["at"] = ["other", "product"]
            with self.assertRaises(store.Refusal):
                self.call("release", mode="auto", ticket=ticket, version=self.version)
        self.send.assert_not_called()

    def test_changed_policy_invalidates_ticket(self):
        self.call("verify", provider="openai")
        self.allow("ask")
        ticket = self.question("Write a note")["preview"]["ticket"]
        self.allow()
        with self.assertRaises(store.Refusal):
            self.call("release", mode="auto", ticket=ticket, version=self.version)
        self.send.assert_not_called()

    def test_scope_and_parent_ceiling(self):
        self.call("verify", provider="openai")
        self.at = self.lib.call(dict(action="initiative", name="One", type="Other"))["at"]
        child = self.at
        self.allow()
        self.question("Write for child")
        self.send.assert_not_called()
        self.at = self.root
        self.allow(daily=1)
        self.at = child
        self.question("Write for child")
        self.assertEqual(self.call()["remaining"], 0)
        self.at = self.lib.call(dict(action="initiative", name="Two", type="Other", at=self.root))["at"]
        self.assertEqual(self.call()["effective"]["privacy"], "local")
        self.question("Write for sibling")
        self.at = self.lib.call(dict(action="product", name="Harbor"))["at"]
        self.question("Write for harbor")
        self.send.assert_called_once()

    def test_local_and_automatic(self):
        self.call("verify", provider="ollama")
        self.call("verify", provider="openai")
        self.allow()
        for text, mode in [("Translate: hello", "auto"), ("Confidencial. Razona sobre escenarios.", "advanced"),
                           ("Evaluate policy", "local")]:
            self.question(text, mode)
            self.assertEqual(self.send.call_args.args[0], LOCAL)
        self.question("Audit compliance with policy")
        self.assertEqual(self.send.call_args.args[0]["id"], "gpt-5.4-mini")
        self.question("Razona sobre dos escenarios")
        self.assertEqual(self.send.call_args.args[0]["id"], "gpt-5.4")
        self.classify.assert_not_called()

    def test_manual_and_disconnect(self):
        self.call("verify", provider="openai")
        manual = ["openai", "gpt-5.4"]
        with self.assertRaises(store.Refusal):
            self.question("Write this", "manual", manual=manual)
        self.allow()
        self.question("Write this", "manual", manual=manual, effort="high")
        self.assertEqual(self.send.call_args.args[3], "high")
        self.call("disconnect", provider="openai")
        self.assertFalse(self.call()["prefs"]["approved"])
        self.assertFalse(self.router.keys)
        with self.assertRaises(store.Refusal):
            self.question("Write this", "manual", manual=manual)
        self.send.assert_called_once()

    def test_fail_closed(self):
        self.discover.side_effect = OSError()
        self.assertEqual(self.call("verify", provider="ollama")["providers"]["ollama"]["status"], "unavailable")
        self.key.side_effect = p.Failure("auth")
        self.assertEqual(self.call("verify", provider="openai")["providers"]["openai"]["status"], "auth")
        self.key.side_effect = None
        self.discover.side_effect = self.catalog
        self.call("verify", provider="openai")
        self.allow(daily=1)
        self.send.side_effect = p.Failure("rate")
        with self.assertRaises(store.Refusal):
            self.question("Write this")
        self.assertEqual(self.call()["providers"]["openai"]["status"], "rate")
        self.assertEqual(self.call()["remaining"], 0)
        self.send.assert_called_once()

    def test_no_transport_for_private_requests(self):
        self.call("verify", provider="openai")
        self.allow(daily=100)
        for text in ("No lo mandes a la nube.", "Esto se queda aquí.", "Hazlo en mi computadora.",
                     "No quiero compartir este documento.", "Usa solamente recursos locales.",
                     "Keep this on my device.", "Don't send this anywhere.", "Process this offline.",
                     "No lo compartas con nadie.", "Please don’t upload this.", "Keep it here."):
            for mode in ("auto", "economy", "advanced", "manual"):
                try:
                    self.question(text+" Evalúa la gobernanza del borrador.", mode, manual=["openai", "gpt-5.4"])
                except store.Refusal:
                    self.assertEqual(mode, "manual")
                self.send.assert_not_called()

    def test_followup(self):
        self.call("verify", provider="openai")
        self.allow()
        self.question("Analiza las contradicciones entre estos principios.")
        result = self.question("Acorta la respuesta anterior.")
        if "preview" in result:
            self.call("release", mode="auto", ticket=result["preview"]["ticket"], version=self.version)
        self.assertIn("Suggestion", self.send.call_args.args[1])

    def test_local_origin_and_native_faq(self):
        self.call("verify", provider="openai")
        self.call("verify", provider="ollama")
        self.allow()
        self.question("No lo mandes a la nube. Evalúa la gobernanza del borrador.")
        self.question("Ahora tradúcelo al inglés.", "advanced")
        self.assertTrue(all(call.args[0] == LOCAL for call in self.send.call_args_list))
        self.assertIn("Suggestion", self.send.call_args.args[1])
        for text in ("¿Dónde nos quedamos?", "¿Qué falta por decidir?", "¿Qué aprobamos?",
                     "¿En qué estoy trabajando?", "¿Cuál es el siguiente paso?", "¿Qué cambios están pendientes?",
                     "What did we decide?", "Where did we leave off?"):
            msg = self.question(text)["work"]["messages"][-1]
            self.assertEqual(msg["author"], "native")
            self.assertIn("Garden", msg["text"])
        self.assertEqual(self.send.call_count, 2)

    def test_selection_bound_to_release(self):
        self.call("verify", provider="openai")
        self.allow()
        self.lib.call(dict(action="attach", version=0, name="Notes", text="Chosen excerpt"))
        key, = self.lib.call(dict(action="options"))
        self.lib.call(dict(action="draft", version=1, slot="idea", text="Write a note", view=[0, 0, 0, "none"]))
        self.lib.call(dict(action="send", version=2, context={key:"review"}))
        preview = self.call("route", version=3, mode="auto")["preview"]
        self.assertIn("Chosen excerpt", preview["text"])
        self.send.assert_not_called()
        self.call("release", version=3, ticket=preview["ticket"], mode="auto")
        self.assertEqual(self.send.call_args.args[1], preview["text"])
        self.assertNotIn("Chosen excerpt", self.router.path.read_text())

    def test_model_selection(self):
        self.call("verify", provider="openai")
        self.allow()
        self.call("models", provider="openai", models=["gpt-5.5"])
        self.question("Write a note")
        self.assertEqual(self.send.call_args.args[0]["id"], "gpt-5.5")
        self.assertEqual(self.call()["providers"]["openai"]["generated"], ["gpt-5.5"])

    def test_classifier_never_upgrades(self):
        self.call("verify", provider="ollama")
        self.call("verify", provider="openai")
        self.allow()
        self.question("Which of those works better?")
        self.send.assert_not_called()
        self.classify.side_effect = None
        self.classify.return_value = (dict(task_type="complex_reasoning", confidence=1, needs_clarification=False), {})
        self.question("Which of those works better?")
        self.assertEqual(self.send.call_args.args[0], LOCAL)
        self.assertEqual(self.call()["remaining"], 2)



class Catalog(unittest.TestCase):
    def setUp(self):
        self.registry = p.catalog.load()
        self.rows = [{"id": name} for name in self.registry["responses"]]
        self.models = p.catalog.resolve("openai", self.rows, self.registry, {})

    def test_profiles_with_full_catalog(self):
        cases = [
            ("Resume el informe", "economy", "gpt-6-luna"),
            ("Redacta una introducción", "auto", "gpt-6.1-terra"),
            ("Critique this layout", "auto", "gpt-6.2-sol"),
            ("Evalúa la gobernanza", "auto", "gpt-6.2-sol"),
            ("Compare the trade-offs", "auto", "gpt-6.3-astra"),
            ("Write a draft", "advanced", "gpt-6.3-astra"),
            ("Write a draft", "manual", "gpt-5.5"),
            ("Describe la imagen", "auto", "gpt-6.1-terra"),
        ]
        for text, mode, expected in cases:
            with self.subTest(text=text, mode=mode):
                choice, _ = r.choose([LOCAL, *self.models], c.rules(text), mode, ["openai", "gpt-5.5"])
                self.assertEqual(choice["id"], expected)
        self.assertEqual(r.choose([LOCAL, *self.models], "translation", "auto", None)[0], LOCAL)

    def test_favorites_prefer_eligible_models_without_overriding_task_or_manual(self):
        chatgpt_models = [dict(m, provider="chatgpt") for m in self.models]
        favorites = {("chatgpt", "gpt-5.4")}
        models = [LOCAL, *chatgpt_models]
        self.assertEqual(r.choose(models, "editorial_writing", "auto", None, favorites)[0]["id"], "gpt-5.4")
        self.assertEqual(r.choose(models, "translation", "auto", None, favorites)[0], LOCAL)
        self.assertEqual(r.choose(models, "editorial_writing", "manual", ["chatgpt", "gpt-6.1-terra"],
                                  favorites)[0]["id"], "gpt-6.1-terra")

    def test_catalog_boundaries(self):
        blocked = {}
        self.registry["usd_per_million"].pop("gpt-6.1-terra")
        rows = [dict(id="candidate"), dict(id="gpt-6.3-astra", shutdown_date="2000-01-01"),
                dict(id="gpt-6.1-terra"), dict(id="gpt-6-luna", status="unavailable"), dict(id="gpt-6.2-sol")]
        only, = p.catalog.resolve("openai", rows, self.registry, blocked)
        self.assertEqual(only["id"], "gpt-6.2-sol")
        self.assertEqual(set(blocked), {row["id"] for row in rows[:-1]})
        self.assertIsNone(r.choose([only], "summarization", "economy", None)[0])
        with self.assertRaises(store.Refusal):
            r.choose([only], "coding", "manual", ["openai", "candidate"])

    def test_separate_gateway(self):
        blocked = {}
        rows = [dict(id="openai/gpt-6.2-sol", reasoning_options=[dict(type="effort", values=["none", "low"])]),
                dict(id="other/gpt-6.3-astra"), dict(id="openai/gpt-6-luna", pricing={"input": "unknown"})]
        with patch.object(p, "request", side_effect=[dict(balance=2), dict(data=rows)]):
            model, = p.discover("vercel", FAKE, excluded=blocked)
        self.assertEqual(model["efforts"], ["low"])
        self.assertEqual(model["id"], "openai/gpt-6.2-sol")
        self.assertEqual(len(blocked), 2)
        self.assertIsNone(r.reasoning(model, "coding", "advanced"))
        with patch.object(p, "request", return_value=response(model["id"])) as request:
            p.generate(model, "Test", 512, "none", FAKE)
            self.assertNotIn("reasoning", request.call_args.args[2])
            self.assertEqual(request.call_args.args[2]["providerOptions"]["gateway"]["only"], ["openai"])

    def test_effort_matrix(self):
        for m in self.models:
            name = m["id"]
            self.assertEqual("max" in m["efforts"], name.startswith("gpt-6"))
            self.assertEqual("none" in m["efforts"], name not in ("gpt-6.2-sol", "gpt-6.3-astra"))
            for effort in ("none", "max", "minimal", "high"):
                with patch.object(p, "request", return_value=response(name)) as request:
                    p.generate(m, "Test", 256, effort, FAKE)
                    body = request.call_args.args[2]
                    self.assertEqual(body.get("reasoning"), {"effort": effort} if effort in m["efforts"] else None)

    def test_configuration(self):
        for bad in (dict(version=2), dict(usd_per_million={"gpt-5.5": [-1, 2]}),
                    dict(policy=dict(self.registry["policy"], daily=["unreviewed"])),
                    dict(efforts={"legacy": ["impossible"]})):
            with self.assertRaises(ValueError):
                p.catalog.validate(dict(self.registry, **bad))
        self.registry["responses"]["sample"] = self.registry["responses"]["gpt-5.5"]
        self.registry["policy"]["advanced"].insert(0, "sample")
        self.registry["usd_per_million"]["sample"] = [1, 2]
        models = p.catalog.resolve("openai", [*self.rows, dict(id="sample")],
                                   p.catalog.validate(self.registry), {})
        self.assertEqual(r.choose(models, "coding", "advanced", None)[0]["id"], "sample")


if __name__ == "__main__":
    unittest.main()
