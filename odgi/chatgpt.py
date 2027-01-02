"""Sign in with ChatGPT for the loopback Workspace (OpenAI OSS public client)."""
import base64
from contextlib import contextmanager
from datetime import datetime
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from urllib.parse import urlencode, urlsplit
import uuid

from . import advice, catalog, providers, store
from .providers import Failure

AUTH = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
AUTHORIZE = AUTH + "/api/accounts/authorize"
TOKEN = AUTH + "/api/accounts/oauth/token"
DISCOVERY = AUTH + "/.well-known/openid-configuration"
JWKS = AUTH + "/.well-known/jwks.json"
DYNAMIC = "dynamic_agent_client"
CALLBACK = "/auth/callback"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
PLAN_SCOPES = {"resource.invoke", "chatgpt.tokens.use.direct"}
AUTH_ERRORS = {
    "subscription_sharing_user_not_eligible": "plan_ineligible",
    "subscription_sharing_usage_limit_exceeded": "plan_limit",
    "subscription_sharing_usage_unavailable": "unavailable",
    "subscription_sharing_user_unavailable": "unavailable",
    "subscription_sharing_invalid_user": "sign_in",
    "subscription_sharing_unsupported_capability": "plan_capability",
    "subscription_sharing_route_not_supported": "plan_policy",
    "chatpass_v2_scope_not_authorized": "plan_policy",
    "chatpass_v2_invalid_authorization_context": "plan_policy",
}
DEAD_REFRESH = {"invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired",
                "refresh_token_invalidated", "refresh_token_reused"}


class PlanFailure(Failure):
    def __init__(self, status, stage, *, http=None, error=None):
        super().__init__(status)
        self.diagnostic = dict(stage=stage)
        if http is not None:
            self.diagnostic["http"] = http
        if isinstance(error, dict):
            code, param = error.get("code"), error.get("param")
            if isinstance(code, str) and code in AUTH_ERRORS:
                self.diagnostic["code"] = code
            if param in ("model", "input", "store", "stream", "service_tier", "tools", "max_output_tokens"):
                self.diagnostic["parameter"] = param


def parse(raw):
    value = json.loads(raw, object_pairs_hook=advice.unique, parse_constant=advice.invalid_number)
    if not isinstance(value, dict):
        raise Failure("unavailable")
    return value


@contextmanager
def request(url, *, form=None, body=None, token=None):
    client, path = advice.client_for(dict(url=url, timeout=12))
    headers = {"Accept": "text/event-stream" if body is not None else "application/json"}
    data = None
    if form is not None:
        data = urlencode(form).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if body is not None:
        data = store.encode(body)
        headers["Content-Type"] = "application/json"
    if token is not None:
        if not re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,32768}", token):
            raise Failure("sign_in")
        headers["Authorization"] = "Bearer " + token
    try:
        client.request("POST" if data is not None else "GET", path, data, headers)
        yield client.getresponse()
    finally:
        client.close()


def response_json(response, limit=524288):
    raw = response.read(limit + 1)
    if len(raw) > limit:
        raise Failure("unavailable")
    return parse(raw)


def metadata(url):
    with request(url) as response:
        if response.status != 200:
            raise Failure()
        return response_json(response)


def oauth(form):
    with request(TOKEN, form=form) as response:
        if response.status >= 500:
            raise Failure()
        if response.status == 429:
            raise Failure("rate")
        result = response_json(response)
        if response.status != 200:
            code = result.get("error")
            if code in DEAD_REFRESH:
                raise Failure("code_expired" if form["grant_type"] == "authorization_code" else "sign_in")
            raise Failure("plan_policy" if code in ("invalid_client", "unauthorized_client") else "auth")
        return result


def decode(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise Failure("identity")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def b64url(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def der(tag, value):
    """Encode the public RSA key for OpenSSL. Signature validation is delegated."""
    length = len(value)
    if length < 128:
        size = bytes([length])
    else:
        encoded = length.to_bytes((length.bit_length() + 7) // 8, "big")
        size = bytes([128 + len(encoded)]) + encoded
    return bytes([tag]) + size + value


def public_key(jwk):
    if jwk.get("kty") != "RSA" or jwk.get("alg", "RS256") != "RS256" or jwk.get("use", "sig") != "sig":
        raise Failure("identity")
    n, e = decode(jwk["n"]), decode(jwk["e"])
    if not 256 <= len(n) <= 1024 or not 1 <= len(e) <= 8 or not n[0] or not e[0]:
        raise Failure("identity")
    modulus = der(2, (b"\0" if n[0] & 128 else b"") + n)
    exponent = der(2, (b"\0" if e[0] & 128 else b"") + e)
    rsa_key = der(48, modulus + exponent)
    algorithm = bytes.fromhex("300d06092a864886f70d0101010500")
    return der(48, algorithm + der(3, b"\0" + rsa_key))


def identity(token, client, nonce):
    if not isinstance(token, str) or len(token) > 32768:
        raise Failure("identity")
    parts = token.split(".")
    if len(parts) != 3:
        raise Failure("identity")
    try:
        header, claims, signature = parse(decode(parts[0])), parse(decode(parts[1])), decode(parts[2])
    except (ValueError, store.Refusal, RecursionError):
        raise Failure("identity") from None
    if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str) or "crit" in header:
        raise Failure("identity")
    openssl = shutil.which("openssl")
    if not openssl:
        raise Failure("identity_verifier")
    keys = [k for k in metadata(JWKS)["keys"] if k.get("kid") == header["kid"]]
    if len(keys) != 1:
        raise Failure("identity")
    with tempfile.TemporaryDirectory(prefix="odgi-oidc-") as folder:
        key_file = Path(folder) / "key.der"
        sig_file = Path(folder) / "signature"
        key_file.write_bytes(public_key(keys[0]))
        sig_file.write_bytes(signature)
        result = subprocess.run([openssl, "dgst", "-sha256", "-keyform", "DER", "-verify", str(key_file),
                                 "-signature", str(sig_file)], input=".".join(parts[:2]).encode("ascii"),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    if result.returncode:
        raise Failure("identity")
    audience = claims.get("aud")
    subject = claims.get("sub")
    if (claims.get("iss") != AUTH or audience not in (client, [client]) or claims.get("azp", client) != client
            or type(claims.get("exp")) is not int or claims["exp"] <= time.time()
            or claims.get("nonce") != nonce or not isinstance(subject, str) or not 1 <= len(subject) <= 512):
        raise Failure("identity")
    return claims


def plan_error(response):
    try:
        value = response_json(response, 65536)
    except (ValueError, Failure, store.Refusal, RecursionError):
        value = {}
    error = value.get("error")
    code = error.get("code") if isinstance(error, dict) else None
    status = {401: "sign_in", 403: "plan_policy", 429: "rate"}.get(response.status, "unavailable")
    return PlanFailure(AUTH_ERRORS.get(code, status) if isinstance(code, str) else status,
                       "admission", http=response.status, error=error)


def model_catalog(token):
    with request(RESOURCE + "/models", token=token) as response:
        if response.status != 200:
            raise plan_error(response)
        value = response_json(response, 4_000_000)
    if not isinstance(value.get("models"), list):
        raise Failure("catalog_error")
    models, seen = [], set()
    registry = catalog.load()
    for item in value["models"]:
        if not isinstance(item, dict):
            raise Failure("catalog_error")
        slug, name = item.get("slug"), item.get("display_name")
        if item.get("visibility") != "list" or not isinstance(slug, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}", slug):
            continue
        if slug in seen:
            continue
        name = name if isinstance(name, str) and 0 < len(name) <= 128 and name.isprintable() else slug
        providers.check_key(name, token)
        providers.check_key(slug, token)
        spec = registry["responses"].get(slug, {})
        rank = {k: order.index(slug) for k, order in registry["policy"].items() if slug in order}
        models.append(dict(provider="chatgpt", id=slug, name=name, efforts=[], rank=rank, vision=spec.get("vision", False)))
        seen.add(slug)
    return models


def stream_events(response):
    remaining, end = 2_000_000, time.monotonic() + 90
    data = []
    while time.monotonic() < end and remaining > 0:
        line = response.readline(min(remaining, 262144) + 1)
        if not line:
            return
        remaining -= len(line)
        if remaining < 0 or len(line) > 262144:
            break
        if line in (b"\n", b"\r\n"):
            if data:
                yield parse(b"\n".join(data))
                data.clear()
        elif line.startswith(b"data:"):
            item = line[5:].strip()
            if item == b"[DONE]":
                return
            data.append(item)
    raise Failure()


def generate(token, model, text, limit):
    body = dict(model=model, input=[dict(role="user", content=text)], store=False, stream=True)
    with request(RESOURCE + "/responses", body=body, token=token) as response:
        if response.status != 200:
            raise plan_error(response)
        # Streaming was requested explicitly. Recognize it by its event framing
        # and successful terminal event, as the OpenAI streaming client does.
        characters = 0
        deltas = []
        for event in stream_events(response):
            kind = event.get("type")
            if kind in ("error", "response.failed", "response.incomplete"):
                error = (event.get("response") or {}).get("error") or event.get("error") or event
                code = error.get("code")
                raise PlanFailure(AUTH_ERRORS.get(code, "unavailable") if isinstance(code, str) else "unavailable",
                                  "stream_error", error=error)
            if kind in ("response.output_text.delta", "response.reasoning_summary_text.delta"):
                characters += len(event["delta"])
                if characters > min(32000, limit * 8):
                    raise Failure("plan_output")
                if kind == "response.output_text.delta":
                    deltas.append(event["delta"])
            if kind != "response.completed":
                continue
            raw = event["response"]
            if raw["status"] != "completed":
                raise PlanFailure("plan_response", "response_status")
            if not re.fullmatch(re.escape(model) + r"(?:-\d{4}-\d{2}-\d{2})?", raw["model"]):
                raise PlanFailure("plan_response", "model_mismatch")
            if any(o["type"] not in ("reasoning", "message") for o in raw["output"]):
                raise PlanFailure("plan_response", "output_type")
            messages = [o for o in raw["output"] if o["type"] == "message"]
            if any(m["role"] != "assistant" or any(c["type"] != "output_text" for c in m["content"]) for m in messages):
                raise PlanFailure("plan_response", "content_type")
            answer = "".join(c["text"] for m in messages for c in m["content"]) if messages else "".join(deltas)
            counts = providers.usage(raw.get("usage") or {}, "input_tokens", "output_tokens")
            if counts["output"] is None or counts["output"] > limit or len(answer) > min(32000, limit * 8):
                raise Failure("plan_output")
            if not answer.strip():
                raise Failure()
            providers.check_key(answer, token)
            return answer, counts
    raise PlanFailure("plan_response", "stream_incomplete", http=200)


class Session:
    """One process-independent Workspace lock surrounds callers of these methods."""
    def __init__(self, vault):
        self.vault = vault
        self.pending = None
        self.retry = None

    def record(self, slot, value=None):
        key = "chatgpt:" + slot
        if value is not None:
            self.vault.access(key, "set", json.dumps(value, separators=(",", ":"), ensure_ascii=True))
            return value
        raw = self.vault.access(key)
        return parse(raw) if raw else {}

    def start(self, config, redirect, slot=None, retry=False):
        if not shutil.which("openssl"):
            raise Failure("identity_verifier")
        if slot is not None and slot not in config.get("accounts", []):
            raise Failure("sign_in")
        if slot is None and len(config.get("accounts", [])) >= 12:
            raise Failure("plan_accounts")
        old = self.record(slot) if slot else {}
        host = config.setdefault("host", uuid.uuid4().urn)
        client = old.get("client_id", DYNAMIC)
        if retry and self.retry and self.retry["until"] > time.monotonic():
            prior = self.retry
            client, slot, old = prior["client"], prior["slot"], prior["old"]
        self.retry = None
        state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
        self.pending = dict(state=state, nonce=nonce, verifier=verifier, redirect=redirect, client=client,
                            slot=slot, old=old, until=time.monotonic() + 600)
        query = dict(client_id=client, ext_agent_host_id=host, response_type="code", redirect_uri=redirect,
                     scope=SCOPES, resource=RESOURCE, state=state, nonce=nonce, code_challenge_method="S256",
                     code_challenge=b64url(hashlib.sha256(verifier.encode("ascii")).digest()))
        if client == DYNAMIC:
            query["agent_name_hint"] = "ODGI"
        elif "chatgpt.tokens.use.direct" not in old.get("scopes", []):
            query["prompt"] = "consent"
        return AUTHORIZE + "?" + urlencode(query)

    def finish(self, query, config):
        attempt = self.pending
        returned_state = query.get("state", "")
        if (not attempt or not returned_state.isascii() or not hmac.compare_digest(attempt["state"], returned_state)):
            raise Failure("oauth_state")
        self.pending = None
        if attempt["until"] <= time.monotonic():
            raise Failure("oauth_state")
        if "error" in query:
            raise Failure("consent" if query["error"] == "access_denied" else "auth")
        code, client = query.get("code"), query.get("client_id", attempt["client"])
        if (not code or len(code) > 4096 or client == DYNAMIC or not re.fullmatch(r"[A-Za-z0-9._~-]{1,256}", client)
                or attempt["client"] not in (DYNAMIC, client)):
            raise Failure("identity")
        old = attempt["old"]
        try:
            result = oauth(dict(grant_type="authorization_code", client_id=client, code=code,
                                redirect_uri=attempt["redirect"], code_verifier=attempt["verifier"], resource=RESOURCE))
        except Failure as error:
            if error.status == "code_expired":
                self.retry = dict(client=client, slot=attempt["slot"], old=old, until=time.monotonic() + 600)
            raise
        claims = identity(result.get("id_token"), client, attempt["nonce"])
        if old and claims["sub"] != old["subject"]:
            raise Failure("identity")
        email = claims.get("email", "")
        if not isinstance(email, str) or len(email) > 254 or not email.isprintable():
            email = ""
        account = dict(client_id=client, subject=claims["sub"], email=email, id_token=result["id_token"])
        slot = attempt["slot"] or secrets.token_hex(16)
        self.record(slot, self.tokens(account, result))
        if attempt["slot"] is None:
            config.setdefault("accounts", []).append(slot)
        config["active"] = slot
        return slot

    def tokens(self, account, result):
        scopes = result.get("scope")
        if scopes is not None and (not isinstance(scopes, str) or len(scopes) > 1024):
            raise Failure("identity")
        scopes = scopes.split() if scopes is not None else account.get("scopes", [])
        access = result.get("access_token")
        refresh = result.get("refresh_token")
        expiry = result.get("expires_in")
        if (str(result.get("token_type", "")).lower() != "bearer" or not isinstance(access, str)
                or not 16 <= len(access) <= 32768 or type(expiry) is not int or not 1 <= expiry <= 86400
                or ("offline_access" in scopes and (not isinstance(refresh, str) or not 8 <= len(refresh) <= 32768))):
            raise Failure("identity")
        earliest = result.get("earliest_refresh_at")
        if isinstance(earliest, str):
            try:
                earliest = datetime.fromisoformat(earliest.replace("Z", "+00:00")).timestamp()
            except ValueError:
                earliest = None
        return dict(account, access_token=access, refresh_token=refresh, scopes=scopes, expires_at=time.time() + expiry,
                    earliest=earliest if type(earliest) in (int, float) else 0)

    def access(self, slot):
        if not slot:
            raise Failure("sign_in")
        account = self.record(slot)
        if not account.get("access_token"):
            raise Failure("sign_in")
        if not PLAN_SCOPES <= set(account["scopes"]):
            raise Failure("consent")
        now = time.time()
        if now >= account["expires_at"] and not account.get("refresh_token"):
            self.clear(slot, account)
            raise Failure("sign_in")
        if (account.get("refresh_token") and account["expires_at"] - now <= 60
                and (now >= account["earliest"] or now >= account["expires_at"])):
            try:
                result = oauth(dict(grant_type="refresh_token", client_id=account["client_id"],
                                    refresh_token=account["refresh_token"], resource=RESOURCE))
            except Failure as error:
                if error.status == "sign_in":
                    self.clear(slot, account)
                raise
            account = self.record(slot, self.tokens(account, result))
            if not PLAN_SCOPES <= set(account["scopes"]):
                raise Failure("consent")
        return account["access_token"]

    def clear(self, slot, account):
        if account:
            self.record(slot, {key: account[key] for key in ("client_id", "subject", "email", "scopes") if key in account})

    def disconnect(self, slot):
        account = self.record(slot)
        refresh = account.get("refresh_token")
        revoked = not refresh
        if refresh:
            for pause in (0, 1):
                time.sleep(pause)
                try:
                    endpoint = metadata(DISCOVERY)["revocation_endpoint"]
                    parsed = urlsplit(endpoint)
                    if (parsed.scheme != "https" or parsed.netloc != "auth.openai.com" or not parsed.path
                            or parsed.query or parsed.fragment):
                        break
                    with request(endpoint, form=dict(token=refresh, token_type_hint="refresh_token",
                                                     client_id=account["client_id"])) as response:
                        revoked = response.status == 200
                        if response.status < 500:
                            break
                except providers.ERRORS:
                    pass
        self.clear(slot, account)
        return revoked

    def accounts(self, config):
        rows = []
        for index, slot in enumerate(config.get("accounts", []), 1):
            account = self.record(slot)
            label = "Cuenta " + str(index)
            if account.get("email"):
                label += " · " + account["email"]
            rows.append(dict(id=slot, label=label, active=slot == config.get("active")))
        return rows
