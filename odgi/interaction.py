"""Private interaction state. No changes to the project journal or DGF."""
import base64
import binascii
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import threading
import wave

from .store import Refusal, atomic, digest, encode, location, locked, owned, require

DEFAULTS = dict(appearance="system", accent="indigo", language="es", shortcut="")
ACCENTS = {"indigo": "#5048be", "teal": "#007067", "berry": "#a5235a"}


def label(value):
    require(isinstance(value, str) and value.isprintable() and len(value) <= 120, "Check instance name.")
    name = re.sub(r"(?:\s+dgf)+$", "", value.strip(), flags=re.I)
    require(name and name.lower() != "dgf", "Enter an instance name.")
    return name + " DGF"


def luminance(color):
    def channel(offset):
        c = int(color[offset:offset + 2], 16) / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(channel(i) * weight for i, weight in zip((1, 3, 5), (.2126, .7152, .0722)))


def tokens(accent, dark):
    color = ACCENTS.get(accent, accent)
    require(re.fullmatch("#[a-fA-F0-9]{6}", color), "Choose an accent or #RRGGBB.")
    surface, ink = ("#000000", "#ffffff") if dark else ("#ffffff", "#000000")
    # Preserve the requested swatch and derive a readable foreground variant.
    for step in range(101):
        mixed = "#" + "".join("%02x" % round((int(color[i:i+2], 16) * (100-step)
                                              + int(ink[i:i+2], 16) * step) / 100) for i in (1, 3, 5))
        a, b = sorted([luminance(surface), luminance(mixed)])
        if (b + .05) / (a + .05) >= 4.5:
            return dict(surface=surface, text=ink, accent=mixed, onAccent=surface, swatch=color)


def update(q):
    """A session is bound to the launching project. Never open a root from user input."""
    with locked() as state:
        folder = location().parent
        key = digest(encode([state["binding"], state["token"]]))
        path = folder / "interaction-v1.json"
        with (folder / "interaction.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = dict(personal=DEFAULTS.copy(), instances={}, products={}, active=None)
            if path.exists():
                owned(path)
                data = json.loads(path.read_bytes())
            product = data["products"].setdefault(key, dict(name=state["name"], drafts={}, instance=key))
            instances = data["instances"]
            instances.setdefault(key, state["name"] if state["name"].lower() != "dgf" else "My")
            def version():
                return digest(encode([product, instances[product["instance"]], data["personal"]]))

            op = q.get("op", "read")
            if op != "read":
                require(q.get("product") == key and q.get("version") == version(), "Reload before editing.")
                if op == "activate":
                    data["active"] = key
                elif op == "identity":
                    instance = product["instance"]
                    if "instance" in q:
                        require(re.fullmatch("[a-zA-Z0-9_-]{1,50}", q["instance"]), "Check instance ID.")
                        instance = "shared_" + q["instance"]
                    label(q["name"])
                    require(instance == product["instance"] or instance not in instances
                            or instances[instance] == q["name"], "Check shared instance name.")
                    instances[instance] = q["name"]
                    product["instance"] = instance
                elif op == "preferences":
                    prefs = {k: q.get(k, v) for k, v in data["personal"].items()}
                    require(prefs["appearance"] in ("light", "dark", "system")
                            and prefs["language"] in ("en", "es")
                            and re.fullmatch("([A-Z])?", prefs["shortcut"]), "Check personal settings.")
                    tokens(prefs["accent"], False)
                    data["personal"] = prefs
                elif op == "reset":
                    data["personal"] = DEFAULTS.copy()
                else:
                    slot = q.get("slot", "idea")
                    require(re.fullmatch("[a-zA-Z0-9_-]{1,80}", slot), "Check draft slot.")
                    draft = product["drafts"].setdefault(slot, dict(text="", files=[], recovery=None))
                    if op == "draft":
                        files = q.get("files", "").splitlines()
                        from .project import documents
                        require(set(files) <= set(documents(state)), "Reference mapped files only.")
                        draft.update(text=q["text"], files=files)
                    elif op == "cancel":
                        require(draft["text"] or draft["files"], "Nothing to cancel.")
                        draft.update(recovery=[draft["text"], draft["files"]], text="", files=[])
                    elif op == "recover":
                        require(draft["recovery"] and not draft["text"] and not draft["files"],
                                "Preserve the current draft first.")
                        draft["text"], draft["files"] = draft["recovery"]
                        draft["recovery"] = None
                    else:
                        raise Refusal("Unknown draft operation.")
                atomic(path, encode(data), replace=path.exists())
            prefs = data["personal"]
            return dict(version=version(), product=key, active=data["active"],
                        context=product, identity=label(instances[product["instance"]]),
                        personal=prefs, accents=ACCENTS,
                        light=tokens(prefs["accent"], False), dark=tokens(prefs["accent"], True))


def transcribe(pcm, language):
    binary = Path(os.environ.get("ODGI_WHISPER_BIN", ""))
    model = Path(os.environ.get("ODGI_WHISPER_MODEL", ""))
    require(binary.is_absolute() and model.is_absolute() and model.is_file() and os.access(binary, os.X_OK),
            "Set absolute paths for local Whisper and its multilingual model.")
    require(language in ("es", "en") and 0 < len(pcm) <= 640000 and len(pcm) % 2 == 0, "Check PCM segment.")
    with tempfile.TemporaryDirectory() as directory:
        name = str(Path(directory) / "speech.wav")
        with wave.open(name, "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", ""))
            audio.writeframes(pcm)
        try:
            result = subprocess.run([str(binary), "-m", str(model), "-f", name, "-l", language,
                                     "-np", "-nt", "-t", "2"], cwd=directory, timeout=90,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    check=True)
        except (OSError, subprocess.SubprocessError):
            raise Refusal("Local transcription failed. Check model and binary.") from None
        return result.stdout.decode().strip()


_guard = threading.Lock()
_capture = None


def voice(q):
    """One account-wide lease across ports. Expire abandoned browser sessions."""
    global _capture
    with _guard:
        if q["op"] == "start":
            require(_capture is None, "Dictation already active.")
            with locked():
                handle = (location().parent / "voice.lock").open("a+b")
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                handle.close()
                raise Refusal("Dictation already active.") from None
            _capture = dict(handle=handle, ticket=secrets.token_hex(24), busy=False)
        else:
            require(_capture and q["ticket"] == _capture["ticket"], "Recording ended.")
            _capture["timer"].cancel()
        capture = _capture

        def expire():
            global _capture
            with _guard:
                if _capture is capture and capture["timer"] is timer:
                    capture["handle"].close()
                    _capture = None
        timer = threading.Timer(120, expire)
        timer.daemon = True
        capture["timer"] = timer
        timer.start()
        if q["op"] == "end":
            timer.cancel()
            capture["handle"].close()
            _capture = None
            return {}
        if q["op"] == "start":
            return dict(ticket=capture["ticket"])
        require(q["op"] == "segment" and not capture["busy"], "Wait for the previous segment.")
        capture["busy"] = True
    try:
        try:
            pcm = base64.b64decode(q["audio"], validate=True)
        except binascii.Error:
            raise Refusal("Invalid PCM.") from None
        return dict(text=transcribe(pcm, q["language"]))
    finally:
        with _guard:
            capture["busy"] = False
