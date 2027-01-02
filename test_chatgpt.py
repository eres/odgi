"""Offline tests for the documented OpenAI OSS sign-in flow."""
from contextlib import contextmanager
import io
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from odgi import chatgpt as c


TOKEN = "fixture.access.token.for.test"
REFRESH = "fixture.refresh.token.v1"
REDIRECT = "http://127.0.0.1:43218/auth/callback"
CLIENT = "oaiapp_synthetic_registration"


def tokens(**changes):
    return dict(dict(token_type="Bearer", access_token=TOKEN, refresh_token=REFRESH,
                     scope=c.SCOPES, expires_in=3600, id_token="fixture.identity.token"), **changes)


class Vault:
    def __init__(self):
        self.values = {}

    def access(self, key, action="get", value=None):
        if action == "set":
            self.values[key] = value
        return self.values.get(key)


class Session(unittest.TestCase):
    def setUp(self):
        self.settings = {}
        self.session = c.Session(Vault())
        self.verify = self.enterContext(patch.object(c, "identity", return_value=dict(sub="fixture", email="example.test")))
        self.exchange = self.enterContext(patch.object(c, "oauth", return_value=tokens()))
        self.enterContext(patch.object(c.shutil, "which", return_value="/fixture/openssl"))

    def start(self, slot=None, retry=False):
        url = self.session.start(self.settings, REDIRECT, slot, retry)
        self.assertEqual(url.split("?")[0], c.AUTHORIZE)
        return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}

    def finish(self, query, **params):
        data = dict(state=query["state"], code="fictional-authorization-code")
        if query["client_id"] == c.DYNAMIC:
            data["client_id"] = CLIENT
        data.update(params)
        return self.session.finish(data, self.settings)

    def test_registration_scope_validation_and_retry(self):
        first = self.start()
        self.assertEqual(first["client_id"], c.DYNAMIC)
        self.assertEqual(first["agent_name_hint"], "ODGI")
        self.assertEqual(first["redirect_uri"], REDIRECT)
        self.assertEqual(first["resource"], c.RESOURCE)
        self.assertEqual(first["scope"], c.SCOPES)
        self.assertEqual(first["code_challenge_method"], "S256")
        self.assertNotEqual(first["code_challenge"], self.session.pending["verifier"])
        with self.assertRaisesRegex(c.Failure, "oauth_state"):
            self.finish(first, state="wrong-state")
        with self.assertRaisesRegex(c.Failure, "consent"):
            self.finish(first, error="access_denied")
        self.exchange.assert_not_called()
        attempt = self.start()
        self.exchange.side_effect = c.Failure("code_expired")
        with self.assertRaisesRegex(c.Failure, "code_expired"):
            self.finish(attempt)
        retry = self.start(retry=True)
        self.assertEqual(retry["client_id"], CLIENT)
        self.assertNotIn("agent_name_hint", retry)
        self.assertEqual(attempt["ext_agent_host_id"], retry["ext_agent_host_id"])
        self.assertNotEqual(attempt["state"], retry["state"])
        self.exchange.side_effect = None
        self.exchange.return_value = tokens(scope="openid profile email", refresh_token=None)
        slot = self.finish(retry)
        with self.assertRaisesRegex(c.Failure, "consent"):
            self.session.access(slot)
        self.assertEqual(self.start(slot)["prompt"], "consent")
        self.assertNotIn(TOKEN, json.dumps(self.settings))

    def test_account_binding_persistence_rotation_and_revocation(self):
        slot = self.finish(self.start())
        form, = self.exchange.call_args.args
        self.assertEqual(form["redirect_uri"], REDIRECT)
        self.assertEqual(form["client_id"], CLIENT)
        self.assertNotIn("client_secret", form)
        other = self.finish(self.start(), client_id="oaiapp_other_fixture")
        self.assertNotEqual(slot, other)
        self.assertEqual(len(self.session.accounts(self.settings)), 2)
        self.session = c.Session(self.session.vault)
        self.assertEqual(self.session.access(slot), TOKEN)
        attempt = self.start(slot)
        self.assertNotIn("id_token_hint", attempt)
        self.verify.return_value = dict(sub="different", email="example.test")
        with self.assertRaisesRegex(c.Failure, "identity"):
            self.finish(attempt)
        current = self.session.record(slot)
        self.assertEqual(current["subject"], "fixture")
        self.session.record(slot, dict(current, expires_at=0))
        self.exchange.return_value = tokens(access_token=TOKEN + ".new", refresh_token=REFRESH + ".new")
        self.assertEqual(self.session.access(slot), TOKEN + ".new")
        self.assertEqual(self.exchange.call_args.args[0]["refresh_token"], REFRESH)
        self.assertNotIn("scope", self.exchange.call_args.args[0])

        @contextmanager
        def revoke(url, *, form):
            self.assertEqual(url, c.AUTH + "/api/accounts/oauth/revoke")
            self.assertEqual(form["token"], REFRESH + ".new")
            yield type("Response", (), {"status": 200})()

        with patch.object(c, "metadata", return_value={"revocation_endpoint": c.AUTH + "/api/accounts/oauth/revoke"}), patch.object(c, "request", revoke):
            self.assertTrue(self.session.disconnect(slot))
        self.assertEqual(self.session.record(slot)["client_id"], CLIENT)
        with self.assertRaisesRegex(c.Failure, "sign_in"):
            self.session.access(slot)
        self.assertEqual(self.session.access(other), TOKEN)

    def test_refresh_terminal_errors_only_clear_session(self):
        slot = self.finish(self.start())
        self.session.record(slot, dict(self.session.record(slot), expires_at=0))
        self.exchange.side_effect = c.Failure("unavailable")
        with self.assertRaisesRegex(c.Failure, "unavailable"):
            self.session.access(slot)
        self.assertEqual(self.session.record(slot)["refresh_token"], REFRESH)
        self.exchange.side_effect = c.Failure("sign_in")
        with self.assertRaisesRegex(c.Failure, "sign_in"):
            self.session.access(slot)
        self.assertNotIn("refresh_token", self.session.record(slot))


class Wire:
    def __init__(self, status, body, media_type="text/event-stream; charset=utf-8"):
        self.status, self.body = status, io.BytesIO(body)
        self.media_type = media_type

    def read(self, size):
        return self.body.read(size)

    def readline(self, size):
        return self.body.readline(size)

    def getheader(self, name, default=""):
        return self.media_type


class Requests(unittest.TestCase):
    def test_models_use_catalog_visibility_and_plan_errors(self):
        model = dict(slug="gpt-fixture", display_name="Fixture ChatGPT", visibility="list")
        for status, code, expected in [
            (429, "subscription_sharing_usage_limit_exceeded", "plan_limit"),
            (403, "subscription_sharing_user_not_eligible", "plan_ineligible"),
            (403, "chatpass_v2_scope_not_authorized", "plan_policy"),
            (503, "subscription_sharing_usage_unavailable", "unavailable"),
        ]:
            response = Wire(status, json.dumps(dict(error=dict(code=code))).encode())
            failure = c.plan_error(response)
            self.assertEqual(failure.status, expected)
            self.assertEqual(failure.diagnostic, dict(stage="admission", http=status, code=code))

        @contextmanager
        def models(url, *, token):
            self.assertEqual(url, c.RESOURCE + "/models")
            self.assertEqual(token, TOKEN)
            value = dict(models=[dict(model, visibility="hidden"), model, model])
            yield Wire(200, json.dumps(value).encode())

        with patch.object(c, "request", models):
            listed, = c.model_catalog(TOKEN)
        self.assertEqual((listed["id"], listed["name"]), ("gpt-fixture", "Fixture ChatGPT"))
        self.assertNotIn("rates", listed)

    def test_stream_requires_completion_and_never_sends_api_only_limits(self):
        result = dict(status="completed", model="gpt-fixture", usage=dict(input_tokens=10, output_tokens=12),
                      output=[dict(type="message", role="assistant",
                                   content=[dict(type="output_text", text="ODGI")])])
        events = [dict(type="response.output_text.delta", delta="ODGI")]

        @contextmanager
        def response(url, *, body, token):
            self.assertEqual((url, token), (c.RESOURCE + "/responses", TOKEN))
            self.assertEqual(body, dict(model="gpt-fixture", input=[dict(role="user", content="Synthetic")],
                                        store=False, stream=True))
            wire = b"".join(b"data: " + json.dumps(event).encode() + b"\n\n" for event in events)
            yield Wire(200, wire, "application/octet-stream")

        with patch.object(c, "request", response):
            with self.assertRaisesRegex(c.Failure, "plan_response"):
                c.generate(TOKEN, "gpt-fixture", "Synthetic", 128)
            events.append(dict(type="response.completed", response=result))
            self.assertEqual(c.generate(TOKEN, "gpt-fixture", "Synthetic", 128), ("ODGI", dict(input=10, output=12)))
            with self.assertRaisesRegex(c.Failure, "plan_output"):
                c.generate(TOKEN, "gpt-fixture", "Synthetic", 8)
            result["output"] = []
            self.assertEqual(c.generate(TOKEN, "gpt-fixture", "Synthetic", 128)[0], "ODGI")
        with patch.object(c, "request", return_value=self.response_for_non_stream()):
            with self.assertRaisesRegex(c.Failure, "plan_response"):
                c.generate(TOKEN, "gpt-fixture", "Synthetic", 128)

    @contextmanager
    def response_for_non_stream(self):
        yield Wire(200, b'{"status":"completed","output":[]}', "application/json")


@unittest.skipUnless(shutil.which("openssl"), "OpenSSL is optional for the offline workspace")
class Signature(unittest.TestCase):
    def test_signature_issuer_audience_expiry_and_nonce(self):
        with TemporaryDirectory() as tmp:
            key = Path(tmp) / "fixture.pem"
            quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                            "-out", str(key)], **quiet)
            modulus = subprocess.check_output(["openssl", "rsa", "-in", str(key), "-modulus", "-noout"],
                                              stderr=subprocess.DEVNULL).decode().strip().split("=", 1)[1]
            jwk = dict(kty="RSA", kid="fixture", alg="RS256", n=c.b64url(bytes.fromhex(modulus)), e="AQAB")
            claims = dict(iss=c.AUTH, aud=CLIENT, exp=int(time.time()) + 60, nonce="fixture-nonce", sub="alice")
            head = c.b64url(json.dumps(dict(alg="RS256", kid="fixture")).encode())

            def signed(**overrides):
                body = c.b64url(json.dumps(dict(claims, **overrides)).encode())
                text = head + "." + body
                sig = subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", str(key)], input=text.encode())
                return text + "." + c.b64url(sig)

            with patch.object(c, "metadata", return_value=dict(keys=[jwk])):
                good = signed()
                self.assertEqual(c.identity(good, CLIENT, "fixture-nonce")["sub"], "alice")
                first, body, sig = good.split(".")
                tampered = ".".join([first, c.b64url(json.dumps(dict(claims, sub="different")).encode()), sig])
                for token in (tampered, signed(iss="https://example.test"), signed(aud="other"),
                              signed(exp=0), signed(nonce="wrong")):
                    with self.assertRaisesRegex(c.Failure, "identity"):
                        c.identity(token, CLIENT, "fixture-nonce")


if __name__ == "__main__":
    unittest.main()
