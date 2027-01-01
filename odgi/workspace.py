"""Local Products & Initiatives host. Started by the workspace command."""
from concurrent.futures import ProcessPoolExecutor
import http.client
import json
import multiprocessing
import os
from pathlib import Path
import re
import signal
import threading

from importlib import resources
import subprocess
from . import advice, interaction, store, ui, starter
from .initiatives import Library

WEB = resources.files("odgi").joinpath("web")
FILES = {
    "/": ("workspace.html", "text/html"),
    "/workspace.css": ("workspace.css", "text/css"),
    "/workspace.js": ("workspace.js", "text/javascript"),
    "/interaction.js": ("interaction.js", "text/javascript"),
    "/pcm.js": ("pcm.js", "text/javascript"),
}


def voice_home(path):
    # The installed service binds custody to cwd and HOME. Never switch either
    # inside the threaded HTTP host or open an adopter's real project.
    os.umask(0o077)
    os.environ["HOME"] = str(path)
    project = path / "speech"
    project.mkdir(mode=0o700, exist_ok=True)
    store.owned(project, True)
    os.chdir(project)
    store.initialize("ODGI", {})


def voice_call(action, q):
    if action == "interaction":
        return interaction.update({})
    return interaction.voice(q)


def models(allowed):
    if not allowed:
        return []
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=2)
    try:
        client.request("GET", "/api/tags")
        data = json.loads(client.getresponse().read(65536))
        return [m["name"] for m in data["models"] if m["name"] in allowed
                and not m.get("remote_host") and not m.get("remote_model")]
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return []
    finally:
        client.close()


def ask(model, text):
    store.require(isinstance(text, str) and 0 < len(text) <= 6000, "Revisa la longitud.")
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=90)
    try:
        body = dict(advice.Ollama.body(model, text), think=False, keep_alive=0)
        client.request("POST", "/api/generate", store.encode(body), {"Content-Type": "application/json"})
        return advice.receive(client, advice.Ollama, model)
    finally:
        client.close()


class Workspace(ui.LocalServer):
    def __init__(self, args):
        super().__init__(("127.0.0.1", args.port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.args = args
        self.library = Library(args.allow)
        self.workers = {}
        self.guard = threading.Lock()
        self.speech = (os.access(os.environ.get("ODGI_WHISPER_BIN", ""), os.X_OK)
                       and Path(os.environ.get("ODGI_WHISPER_MODEL", "")).is_file())

    def speech_call(self, scope, action, q):
        store.require(self.speech and re.fullmatch(r"[0-9a-f]{64}", scope), "Dictado no disponible.")
        with self.guard:
            if scope not in self.workers:
                store.require(len(self.workers) < 32, "Reinicia el servidor.")
                folder = self.library.home / "speech"
                for path in (folder, folder / scope):
                    path.mkdir(mode=0o700, exist_ok=True)
                    store.owned(path, True)
                self.workers[scope] = ProcessPoolExecutor(
                    1, mp_context=multiprocessing.get_context("spawn"),
                    initializer=voice_home, initargs=(path,))
            worker = self.workers[scope]
        return worker.submit(voice_call, action, q).result(timeout=100)

    def server_close(self):
        super().server_close()
        self.library.close()
        for worker in self.workers.values():
            worker.shutdown()


class Handler(ui.Handler):
    def do_GET(self):
        route = self.path.split("?", 1)[0]
        if self.headers.get_all("Host") != [self.server.host] or route not in FILES:
            return self.reply({}, code=403)
        path, media = FILES[route]
        self.reply(WEB.joinpath(path).read_bytes(), media)

    def do_POST(self):
        if (self.path != "/api" or self.headers.get_all("Host") != [self.server.host]
                or self.headers.get_all("Origin") != ["http://" + self.server.host]
                or self.headers.get_all("Content-Type") != ["application/json"]
                or self.headers.get_all("X-Workspace") != ["1"]
                or "Transfer-Encoding" in self.headers):
            return self.reply({}, code=403)
        try:
            length, = self.headers.get_all("Content-Length", [])
            store.require(0 < int(length) <= 1048576, "Tamaño inválido.")
            q = json.loads(self.rfile.read(int(length)), object_pairs_hook=starter.unique)
            self.reply(self.handle_action(q))
        except store.Refusal as exc:
            self.reply(dict(error=str(exc)), code=409)
        except (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, RuntimeError,
                http.client.HTTPException, subprocess.SubprocessError):
            self.reply(dict(error="Servicio local no disponible. Conserva tu texto."), code=409)

    def handle_action(self, q):
        action = q["action"]
        args = self.server.args
        library = self.server.library
        if action == "open":
            return dict(library.call(q), speech=self.server.speech, models=models(args.model))
        if action == "guide":
            name = q["name"]
            store.require(name in ("base-dgf", "memory", "authority-and-scope", "initiatives"), "Guía desconocida.")
            guide = resources.files("odgi").joinpath("docs").joinpath("practice").joinpath(name + ".md")
            if not guide.is_file():
                guide = Path(__file__).resolve().parent.parent / "docs" / "practice" / (name + ".md")
            return dict(text=guide.read_text(encoding="utf-8"))
        if action == "answer":
            raise ValueError
        if action == "ask":
            store.require(q.get("confirm") is True and q["model"] in models(args.model), "Confirma el modelo local.")
            reply = ask(q["model"], library.call(q))
            return library.call(dict(q, action="answer", reply=reply))
        if action in ("voice", "interaction"):
            return self.server.speech_call(store.digest(store.encode(q["at"])), action, q)
        return library.call(q)


def serve(args):
    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    with Workspace(args) as server:
        print("http://" + server.host + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
