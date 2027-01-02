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
from urllib.parse import parse_qs

from importlib import resources
import subprocess
from . import chatgpt, experience, interaction, store, ui, starter, providers
from .routing import Router
from .initiatives import Library

WEB = resources.files("odgi").joinpath("web")
FILES = {
    "/": ("workspace.html", "text/html"),
    "/workspace.css": ("workspace.css", "text/css"),
    "/routing.js": ("routing.js", "text/javascript"),
    "/experience.js": ("experience.js", "text/javascript"),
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


class Workspace(ui.LocalServer):
    def __init__(self, args):
        origins = getattr(args, "ollama_origin", ())
        for origin in origins:
            match = re.fullmatch(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})", origin)
            store.require(match and int(match[1]) <= 65535, "Usa http://127.0.0.1:PUERTO para autorizar Ollama.")
        super().__init__(("127.0.0.1", args.port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.args = args
        self.library = Library(args.allow)
        self.experience = experience.Experience(self.library)
        self.router = Router(self.library, args.model, origins)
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
        route, _, query = self.path.partition("?")
        if self.headers.get_all("Host") != [self.server.host]:
            return self.reply({}, code=403)
        if route == chatgpt.CALLBACK:
            return self.chatgpt_callback(query)
        if route not in FILES:
            return self.reply({}, code=403)
        path, media = FILES[route]
        self.reply(WEB.joinpath(path).read_bytes(), media)

    def chatgpt_callback(self, query):
        status = "oauth_state"
        try:
            if len(query) <= 8192:
                params = parse_qs(query, keep_blank_values=True, max_num_fields=12, strict_parsing=True)
                if all(len(values) == 1 for values in params.values()):
                    status = self.server.router.finish_chatgpt({key: values[0] for key, values in params.items()})
        except (store.Refusal, OSError, ValueError, TypeError, KeyError):
            status = "unavailable"
        self.send_response(303)
        self.send_header("Location", "/#chatgpt=" + status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", "0")
        self.end_headers()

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
        library = self.server.library
        if action == "open":
            result = library.call(q)
            return dict(result, speech=self.server.speech)
        if action in ("experience", "experienceSettings", "experienceRecord"):
            return self.server.experience.call(q)
        if action == "guide":
            name = q["name"]
            store.require(name in ("base-dgf", "memory", "authority-and-scope", "initiatives", "experience"), "Guía desconocida.")
            guide = resources.files("odgi").joinpath("docs").joinpath("practice").joinpath(name + ".md")
            if not guide.is_file():
                guide = Path(__file__).resolve().parent.parent / "docs" / "practice" / (name + ".md")
            return dict(text=guide.read_text(encoding="utf-8"))
        if action in ("answer", "ask"):
            raise ValueError
        if action in ("connect", "verify", "models", "disconnect", "preferences", "favorites", "info", "route", "release",
                      "cancelPreview", "chatgptStart", "chatgptWelcome"):
            store.require(type(q["at"]) is list and len(q["at"]) == 2 and all(
                isinstance(part, str) for part in q["at"]), "Revisa el contexto.")
            if action not in ("route", "release"):
                library.call(dict(action="scope", at=q["at"]))
            return self.server.router.call(q, "http://" + self.server.host + chatgpt.CALLBACK)
        if action in ("voice", "interaction"):
            return self.server.speech_call(store.digest(store.encode(q["at"])), action, q)
        return library.call(q)


def serve(args):
    def stop(*_):
        raise KeyboardInterrupt

    # Keep API credentials out of spawned Git, custody and speech processes.
    providers.SERVER_KEYS.update({name: os.environ.pop(name) for name in providers.KEYS.values()
                                  if name in os.environ})
    signal.signal(signal.SIGTERM, stop)
    with Workspace(args) as server:
        print("http://" + server.host + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
