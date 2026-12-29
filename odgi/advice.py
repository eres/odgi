"""Optional project advisers. A request never receives the project or its authority."""
import http.client
import json
import os
import re
import secrets
import sys
import time
from urllib.parse import urlsplit

from .store import Refusal, digest, encode, locked, require, save


class Fiction:
    @staticmethod
    def body(model, question):
        return {"question": question}

    @staticmethod
    def text(response):
        return "Fictional suggestion: try a sign-in wall. Consider who would lose access."


class Ollama:
    @staticmethod
    def body(model, question):
        return dict(model=model, prompt=question, stream=False)

    @staticmethod
    def text(response):
        require(response["done"] is True and response.get("done_reason", "stop") == "stop", "Incomplete generation.")
        return response["response"]


class Chat:
    @staticmethod
    def body(model, question):
        return dict(model=model, messages=[dict(role="user", content=question)], stream=False)

    @staticmethod
    def text(response):
        choice, = response["choices"]
        msg = choice["message"]
        require(choice["finish_reason"] == "stop" and msg["role"] == "assistant"
                and msg.get("refusal") is None and not any(k in msg for k in ("tool_calls", "function_call")), "Expected one text answer.")
        return msg["content"]


ADAPTERS = {"fiction": Fiction, "ollama": Ollama, "compatible": Chat}


def register(top, sub):
    group = sub(top, "adviser", "Manage one optional provider").add_subparsers(dest="op", required=True)
    sub(group, "list", "Show configuration, last exposure and available adapters")
    sub(group, "test", "Validate local settings without contacting any service")
    p = sub(group, "configure", "Replace adapter or disable advice")
    p.add_argument("provider", choices=["off", *ADAPTERS])
    p.add_argument("--url", help="exact endpoint, no credentials or query")
    p.add_argument("--model")
    p.add_argument("--timeout", type=int, default=10, choices=range(1, 61), metavar="SECONDS")
    p.add_argument("--direct", action="store_true", help="Ollama only, request think=false")
    p.add_argument("--use-key", action="store_true", help="send ODGI_ADVISER_KEY as Bearer over HTTPS")
    turns = sub(top, "advise", "Prepare, explicitly send, or interrupt").add_subparsers(dest="op", required=True)
    sub(turns, "cancel", "Stop this turn. Earlier disclosure cannot be recalled")
    sub(turns, "prepare", "Preview exact destination and question", "id question")
    p = sub(turns, "send", "Approve this one preview and attest clearance and non-retention", "id question")
    p.add_argument("--authorize", required=True)
    p.add_argument("--non-retaining", action="store_true", required=True)


def settings(a):
    require(not a.direct or a.provider == "ollama", "Direct answers require Ollama.")
    if a.provider in ("off", "fiction"):
        require(not (a.url or a.model or a.use_key), "No endpoint or credentials for this adapter.")
        return None if a.provider == "off" else dict(provider="fiction", model=None, url=None, key=False)
    require(a.model and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}", a.model), "Choose a model.")
    require(a.url and re.fullmatch(r"https?://[A-Za-z0-9.-]+(:[0-9]+)?/[A-Za-z0-9._/-]*", a.url),
            "Supply a full endpoint without credentials, query or fragment.")
    parsed = urlsplit(a.url)
    require(parsed.hostname and parsed.port != 0 and not parsed.path.startswith("//")
            and ".." not in parsed.path.split("/"), "Invalid destination.")
    local = parsed.hostname == "127.0.0.1"
    require(parsed.scheme == "https" or local, "Use HTTPS outside 127.0.0.1.")
    require(not a.use_key or (parsed.scheme == "https" and a.provider == "compatible"), "Credentials require HTTPS.")
    require(a.provider != "ollama" or local, "Ollama uses 127.0.0.1.")
    return dict(provider=a.provider, model=a.model, url=a.url, key=a.use_key, timeout=a.timeout, direct=a.direct)


def client_for(config):
    """Construct a direct connection for a destination validated by settings()."""
    url = urlsplit(config["url"])
    client = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    return client(url.hostname, url.port, timeout=config["timeout"]), url.path


def headers(config):
    result = {"Content-Type": "application/json"}
    if config["key"]:
        key = os.environ.get("ODGI_ADVISER_KEY", "")
        require(re.fullmatch("[!-~]{1,4096}", key), "Set ODGI_ADVISER_KEY privately.")
        result["Authorization"] = "Bearer " + key
    return result


def manage(state, a):
    if a.op == "configure":
        state["provider"] = settings(a)
        state.pop("turn", None)
        save(state)
    config = state.get("provider")
    if a.op == "test":
        require(config, "Advice disabled.")
        headers(config)
    return dict(available=list(ADAPTERS), configured=config, network_tested=False,
                turn=state.get("turn", {}).get("phase"), last_exposure=state.get("exposure", "none"))


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "Duplicate provider fields.")
    return d


def invalid_number(token):
    raise ValueError("Invalid JSON constant")


def receive(connection, adapter, model=None):
    if connection is None:
        return adapter.text(None)
    response = connection.getresponse()
    require(response.status == 200, "Provider refused or model unavailable.")
    length = response.getheader("Content-Length")
    if length is not None:
        require(length.isdecimal() and int(length) <= 65536 and not response.chunked, "Bad length.")
    data = response.read(65537)
    require(length is None or len(data) == int(length), "Truncated response.")
    require(len(data) <= 65536, "Provider reply too large.")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid_number)
    require(isinstance(value, dict) and "error" not in value, "Provider returned an error.")
    if adapter is Ollama:
        require(value.get("model", model) == model and not any(
            field in value for field in ("tool_calls", "function_call")), "Unexpected Ollama response.")
    text = adapter.text(value)
    require(isinstance(text, str) and text.strip() and len(text) <= 8192, "Invalid provider text.")
    text.encode("utf-8")
    return text


def turn(a, held, review, present=None, local_only=False, research=False):
    connection = None
    invoked = False
    try:
        with locked() as state:
            exposure = state.get("exposure", "none")
            if a.op == "cancel":
                state.pop("turn", None)
                save(state)
                return dict(status="cancelled", last_exposure=exposure)
            cfg = state.get("provider")
            require(cfg, "Advice disabled. See adviser list.")
            if local_only:
                require(cfg["provider"] == "fiction" or
                        (cfg["provider"] == "ollama" and cfg["url"] == "http://127.0.0.1:11434/api/generate"),
                        "Select a local adviser first.")
            require(not held(state) and (research or state["choices"].get(a.id, {}).get("standing") == "open"),
                    "Need an open choice without holds.")
            require(0 < len(a.question) <= 4096 and a.question.strip(), "Supply a short question.")
            adapter = ADAPTERS[cfg["provider"]]
            body = adapter.body(cfg["model"], a.question)
            if cfg.get("direct"):
                body["think"] = False
            revision = review(state, a.id)["revision"]
            if a.op == "prepare":
                state["turn"] = dict(nonce=secrets.token_hex(16), phase="ready", created=time.time())
                save(state)
            current = state.get("turn", {})
            require(current.get("phase") == "ready" and 0 <= time.time()-current["created"] < 300,
                    "No live preview. Prepare again.")
            nonce = current["nonce"]
            approval = digest(encode([nonce, revision, cfg, body]))
            if a.op == "prepare":
                return dict(destination=cfg, request=body, authorize=approval, last_exposure=exposure)
            require(approval == a.authorize, "Preview changed. No transmission.")
            request_headers = headers(cfg)
            if cfg["url"]:
                connection, path = client_for(cfg)
            current["phase"] = "connecting"
            save(state)
        if connection:
            connection.connect()
            connection.auto_open = False
        with locked() as state:
            current = state.get("turn", {})
            require(current.get("nonce") == nonce and current.get("phase") == "connecting"
                    and 0 <= time.time()-current["created"] < 300 and not held(state)
                    and state.get("provider") == cfg and review(state, a.id)["revision"] == revision,
                    "Turn cancelled or changed before send.")
            current["phase"] = "consumed"
            if connection:
                state["exposure"] = "possible"
            save(state)  # irrevocable single-use boundary before any request
            if connection:
                invoked = True
                connection.request("POST", path, body=encode(body), headers=request_headers)
        answer = receive(connection, adapter, cfg["model"])
        if cfg["key"]:
            require(request_headers["Authorization"][7:] not in answer, "Credential echo.")
        with locked() as state:
            live = state.get("turn", {})
            require(live.get("nonce") == nonce and live.get("phase") == "consumed"
                    and 0 <= time.time()-live["created"] < 300 and not held(state)
                    and review(state, a.id)["revision"] == revision, "Late answer discarded.")
            state.pop("turn")
            if connection:
                state["exposure"] = "sent"
            save(state)
            # Serialize presentation with interventions. Escape control and direction characters.
            result = dict(untrusted_advice=answer, provider=cfg["provider"],
                          last_exposure=state.get("exposure", "none"))
            if present:
                present(result)
            else:
                print(json.dumps(result), flush=True)
    except (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError,
            http.client.HTTPException, Refusal) as exc:
        if invoked:
            raise Refusal("No usable reply. Data may have left this device. No automatic retry.") from None
        if isinstance(exc, Refusal):
            raise
        raise Refusal("Check local custody, configuration and selected context.") from None
    except KeyboardInterrupt:
        if invoked:
            print("Interrupted. Delivery possible. No automatic retry.", file=sys.stderr)
        raise
    finally:
        if connection:
            connection.close()
