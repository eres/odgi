"""Workspace provider registry. Fixed direct destinations, no redirects or retries."""
import http.client
import json
import re
import subprocess
import sys

from . import advice, store
from .intelligence import check_key

HOSTS = {"ollama": "http://127.0.0.1:11434", "openai": "https://api.openai.com",
         "vercel": "https://ai-gateway.vercel.sh"}
SERVER_KEYS = {}
KEYS = {"openai": "OPENAI_API_KEY", "vercel": "AI_GATEWAY_API_KEY"}
# Compatibility table, intersected with the provider catalog. Standard USD / million tokens.
RATES = {"gpt-5.4-mini": (0.75, 4.5), "gpt-5.4": (2.5, 15), "gpt-5.5": (5, 30)}
EFFORTS = ["none", "low", "medium", "high", "xhigh"]


class Failure(Exception):
    def __init__(self, status="unavailable"):
        self.status = status


def credential(provider):
    key = SERVER_KEYS.get(KEYS[provider])
    if not key and sys.platform == "darwin":
        # Keychain Access generic password, service ODGI, account = environment variable name.
        result = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "ODGI",
                                 "-a", KEYS[provider], "-w"], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=15)
        if result.returncode == 0:
            key = result.stdout.decode().strip()
    if not key or not re.fullmatch(r"[!-~]{8,4096}", key):
        raise Failure("auth")
    return key


def request(provider, path, body=None, key=None):
    if provider != "ollama" and not key:
        raise Failure("auth")
    headers = {"Content-Type": "application/json"}
    if key:
        store.require(provider != "ollama", "Destino incorrecto.")
        headers["Authorization"] = "Bearer " + key
    client, route = advice.client_for(dict(url=HOSTS[provider] + path,
                                          timeout=90 if path.endswith(("generate", "responses")) else 6))
    try:
        client.request("GET" if body is None else "POST", route,
                       None if body is None else store.encode(body), headers)
        r = client.getresponse()
        limit = 8_000_000 if path.endswith(("/models", "/show")) else 262144
        raw = r.read(limit + 1)
        if r.status in (401, 403):
            raise Failure("auth")
        if r.status == 402 or (r.status == 429 and b"insufficient_quota" in raw):
            raise Failure("budget")
        if r.status == 429:
            raise Failure("rate")
        if r.status != 200 or len(raw) > limit:
            raise Failure()
        value = json.loads(raw, object_pairs_hook=advice.unique, parse_constant=advice.invalid_number)
        if not isinstance(value, dict) or "error" in value and value["error"] is not None:
            raise Failure()
        if key:
            check_key(value, key)
        return value
    finally:
        client.close()


ERRORS = (Failure, store.Refusal, OSError, http.client.HTTPException, ValueError, TypeError,
          IndexError, KeyError, AttributeError, subprocess.SubprocessError, RecursionError)


def installed(item):
    return not (item.get("remote_host") or item.get("remote_model"))


def local_model(tag):
    name = tag["name"]
    info = request("ollama", "/api/show", {"model": name})
    caps = info.get("capabilities", [])
    if not installed(info) or "completion" not in caps:
        return None
    thinking = info.get("thinking", {}).get("values", [])
    efforts = ["off", "on"] if False in thinking and True in thinking else []
    return dict(provider="ollama", id=name, digest=tag["digest"], efforts=efforts,
                vision="vision" in caps, tier=1, rates=[0, 0])


def discover(provider, key=None, allowed=()):
    if provider == "ollama":
        models = []
        for tag in request(provider, "/api/tags")["models"]:
            name = tag["name"]
            if (installed(tag) and (not allowed or name in allowed)
                    and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}", name)
                    and not name.endswith((":cloud", "-cloud"))):
                model = local_model(tag)
                if model:
                    models.append(model)
        return models
    prefix = ""
    if provider == "vercel":
        # Public model listings cannot authenticate a Gateway key.
        balance = float(request(provider, "/v1/credits", key=key)["balance"])
        if not balance > 0:
            raise Failure("budget")
        prefix = "openai/"
    ids = {m["id"] for m in request(provider, "/v1/models", key=key)["data"]}
    return [dict(provider=provider, id=prefix + name, efforts=EFFORTS, vision=True,
                 tier=2 if name.endswith("-mini") else 3, rates=list(rates))
            for name, rates in RATES.items() if prefix + name in ids]


def usage(raw, a, b):
    return {label: n if type(n) is int and 0 <= n < 10**9 else None
            for label, n in (("input", raw.get(a)), ("output", raw.get(b)))}


def generate(model, text, limit, effort=None, key=None, schema=None):
    provider, name = model["provider"], model["id"]
    if provider == "ollama":
        # Recheck the local tag and digest immediately before each disclosure.
        if model not in discover("ollama", allowed=[name]):
            raise Failure()
        body = dict(advice.Ollama.body(name, text), options=dict(num_predict=limit))
        if schema:
            body["format"] = schema
            body["options"]["temperature"] = 0
            effort = "off"
        if effort in model["efforts"]:
            body["think"] = effort == "on"
        raw = request(provider, "/api/generate", body)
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
