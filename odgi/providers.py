"""Workspace provider registry. Fixed direct destinations, no redirects or retries."""
import http.client
import json
import re
import subprocess
import sys

from . import advice, catalog, credentials, store
from .intelligence import check_key

HOSTS = {"ollama": "http://127.0.0.1:11434", "openai": "https://api.openai.com",
         "vercel": "https://ai-gateway.vercel.sh"}
SERVER_KEYS = {}
KEYS = {"openai": "OPENAI_API_KEY", "vercel": "AI_GATEWAY_API_KEY"}


class Failure(Exception):
    def __init__(self, status="unavailable"):
        self.status = status


def valid_key(key):
    return isinstance(key, str) and re.fullmatch(r"[!-~]{8,4096}", key) is not None


def credential(provider):
    key = SERVER_KEYS.get(KEYS[provider])
    if not key and sys.platform == "darwin":
        # Keychain Access generic password, service ODGI, account = environment variable name.
        result = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "ODGI",
                                 "-a", KEYS[provider], "-w"], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=15)
        if result.returncode == 0:
            key = result.stdout.decode().strip()
        elif result.returncode != 44:  # security: item not found
            raise Failure("storage")
    if not key:
        raise Failure("missing")
    if not valid_key(key):
        raise Failure("invalid")
    return key


def request(provider, path, body=None, key=None, *, origin=None):
    if provider != "ollama" and not key:
        raise Failure("auth")
    headers = {"Content-Type": "application/json"}
    if key:
        store.require(provider != "ollama", "Destino incorrecto.")
        headers["Authorization"] = "Bearer " + key
    client, route = advice.client_for(dict(url=(origin or HOSTS[provider]) + path,
                                          timeout=90 if path.endswith(("generate", "responses")) else 6))
    try:
        client.request("GET" if body is None else "POST", route,
                       None if body is None else store.encode(body), headers)
        r = client.getresponse()
        limit = 8_000_000 if path.endswith(("/models", "/show", "/tags")) else 262144
        raw = r.read(limit + 1)
        error = {}
        if r.status in (401, 429):
            try:
                detail = json.loads(raw).get("error")
                if isinstance(detail, dict):
                    error = detail
            except (AttributeError, ValueError, RecursionError):
                pass
        if r.status == 401:
            if error.get("code") in ("insufficient_permissions", "missing_scope") or (
                    provider == "openai" and "Missing scopes:" in str(error.get("message", ""))):
                raise Failure("permissions")
            raise Failure("auth")
        if r.status == 403:
            raise Failure("permissions")
        if r.status == 402 or (r.status == 429 and error.get("code") in (
                "insufficient_quota", "budget_exceeded", "insufficient_credits", "billing_hard_limit_reached")):
            raise Failure("budget")
        if r.status == 429:
            raise Failure("rate")
        if r.status >= 500:
            raise Failure()
        bad_response = "catalog_error" if path.endswith(("/models", "/show", "/tags")) else "unavailable"
        if r.status != 200 or len(raw) > limit:
            raise Failure(bad_response)
        try:
            value = json.loads(raw, object_pairs_hook=advice.unique, parse_constant=advice.invalid_number)
        except (ValueError, store.Refusal, RecursionError):
            raise Failure(bad_response) from None
        if not isinstance(value, dict) or "error" in value and value["error"] is not None:
            raise Failure(bad_response)
        if key:
            check_key(value, key)
        return value
    finally:
        client.close()


ERRORS = (Failure, store.Refusal, OSError, http.client.HTTPException, ValueError, TypeError,
          IndexError, KeyError, AttributeError, subprocess.SubprocessError, RecursionError, credentials.Unavailable)


def failure_status(error):
    if isinstance(error, (credentials.Unavailable, subprocess.SubprocessError)):
        return "storage"
    return getattr(error, "status", "unavailable")


def installed(item):
    return not (item.get("remote_host") or item.get("remote_model"))


def local_model(tag, options):
    name = tag["name"]
    info = request("ollama", "/api/show", {"model": name}, **options)
    caps = info.get("capabilities", [])
    if not installed(info) or "completion" not in caps:
        return None
    thinking = info.get("thinking", {}).get("values", [])
    efforts = ["off", "on"] if False in thinking and True in thinking else []
    return dict(provider="ollama", id=name, digest=tag["digest"], efforts=efforts,
                vision="vision" in caps, tier=1, rates=[0, 0], **options)


def discover(provider, key=None, allowed=(), excluded=None, *, origin=None, checks=None):
    if provider == "ollama":
        options = dict(origin=origin) if origin else {}
        models = []
        tags = request(provider, "/api/tags", **options).get("models")
        if not isinstance(tags, list) or not all(isinstance(t, dict) and isinstance(t.get("name"), str)
                                                and isinstance(t.get("digest"), str) for t in tags):
            raise Failure("catalog_error")
        for tag in tags:
            name = tag["name"]
            if (installed(tag) and (not allowed or name in allowed)
                    and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}", name)
                    and not name.endswith((":cloud", "-cloud"))):
                model = local_model(tag, options)
                if model:
                    models.append(model)
        return models
    if provider == "vercel":
        # Public model listings cannot authenticate a Gateway key.
        try:
            balance = float(request(provider, "/v1/credits", key=key)["balance"])
        except (ValueError, KeyError, TypeError):
            raise Failure("unavailable") from None
        if checks is not None:
            checks.update(authentication="verified", consumption="available" if balance > 0 else "budget")
        elif not balance > 0:
            raise Failure("budget")
    rows = request(provider, "/v1/models", key=key).get("data")
    if checks is not None:
        checks["authentication"] = "verified"
    if not isinstance(rows, list):
        raise Failure("catalog_error")
    try:
        return catalog.resolve(provider, rows, catalog.load(), {} if excluded is None else excluded)
    except (ValueError, KeyError, TypeError, AttributeError, store.Refusal, OSError):
        raise Failure("catalog_error") from None


def usage(raw, a, b):
    return {label: n if type(n) is int and 0 <= n < 10**9 else None
            for label, n in (("input", raw.get(a)), ("output", raw.get(b)))}


def generate(model, text, limit, effort=None, key=None, schema=None):
    provider, name = model["provider"], model["id"]
    if provider == "ollama":
        options = dict(origin=model["origin"]) if "origin" in model else {}
        # Recheck the local tag and digest immediately before each disclosure.
        if model not in discover("ollama", allowed=[name], **options):
            raise Failure()
        body = dict(advice.Ollama.body(name, text), options=dict(num_predict=limit))
        if schema:
            body["format"] = schema
            body["options"]["temperature"] = 0
            effort = "off"
        if effort in model["efforts"]:
            body["think"] = effort == "on"
        raw = request(provider, "/api/generate", body, **options)
        if raw["model"] != name or not installed(raw) or "tool_calls" in raw:
            raise Failure()
        answer = advice.Ollama.text(raw)
        counts = usage(raw, "prompt_eval_count", "eval_count")
    else:
        body = dict(model=name, input=text, store=False, max_output_tokens=limit)
        if effort in model["efforts"]:
            body["reasoning"] = dict(effort=effort)
        if provider == "vercel":
            body["providerOptions"] = dict(gateway=dict(only=["openai"]))
        raw = request(provider, "/v1/responses", body, key)
        returned = raw["model"].removeprefix("openai/")
        expected = re.escape(name.removeprefix("openai/"))
        if (not re.fullmatch(expected + r"(?:-\d{4}-\d{2}-\d{2})?", returned) or raw["status"] != "completed"
                or any(o["type"] not in ("reasoning", "message") for o in raw["output"])):
            raise Failure()
        msg, = [o for o in raw["output"] if o["type"] == "message"]
        if msg["role"] != "assistant" or any(c["type"] != "output_text" for c in msg["content"]):
            raise Failure()
        answer = "".join(c["text"] for c in msg["content"])
        counts = usage(raw.get("usage") or {}, "input_tokens", "output_tokens")
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 32000:
        raise Failure()
    return answer, counts
