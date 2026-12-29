"""Local application boundary. Only the launching account chooses the project root."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
import json
import os
from pathlib import Path
import secrets
from types import SimpleNamespace
import webbrowser

from . import advice, foundation, interaction, project, sources, starter, store
from .store import Refusal, digest, encode, locked, require

OLLAMA = "http://127.0.0.1:11434/api/generate"
ASSETS = {"/interaction.js": ("interaction.js", "text/javascript"),
          "/pcm.js": ("pcm.js", "text/javascript"),
          "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/foundation.js": ("foundation.js", "text/javascript"),
          "/sources.js": ("sources.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def regular(name, markdown=False):
    path = store.local(name)
    require(not any(p.startswith(".") for p in Path(name).parts), "Choose a visible project file.")
    if markdown:
        require(path.suffix.lower() == ".md", "Choose a Markdown file ending in .md.")
    if path.exists():
        info = path.lstat()
        require(path.is_file() and info.st_uid == os.geteuid() and info.st_nlink == 1
                and info.st_size <= 262144, "Use a small, owned file without links.")
    return path


def markdown(text):
    data = text.encode("utf-8")
    require(len(data) <= 262144 and b"\0" not in data, "Use Markdown text up to 256 KiB.")
    return data


def setup(q):
    if store.location().exists():
        state = store.load()
        require(not state["ready"], "Project already initialized.")
        plan = state["plan"]
    else:
        docs = {}
        if q.get("templates") is True:
            for title, (path, prompt) in starter.DEFAULTS.items():
                docs[path] = "# " + title + "\n\n" + (q["purpose"] if title == "Purpose" else prompt) + "\n"
        for name in q["paths"].splitlines():
            if name.strip():
                docs[name.strip()] = None
        plan = dict(name=q["name"], documents=docs)
    for name, body in plan["documents"].items():
        path = regular(name, True)
        if path.is_file():
            markdown(path.read_bytes().decode("utf-8"))
        elif body is not None:
            markdown(body)
    report = starter.preview(plan)
    proof = digest(encode([plan, report]))
    if q["action"] == "plan":
        return dict(report=report, proof=proof)
    require(q["proof"] == proof, "Setup changed. Preview again.")
    return dict(status=store.initialize(plan["name"], plan, starter.apply, lambda: starter.preview(plan) == report))


def document(state, name, action="open", q=None):
    path = regular(name, True)
    names = project.documents(state)
    if action in ("map", "create"):
        require(name not in names, "Already mapped.")
        if state["rule"]:
            require(store.independent(state["rule"][0], [name]), "Keep the product observation separate.")
        if action == "create":
            require(not path.exists(), "Already exists. Map the file instead.")
            data = markdown(q["text"])
            path.parent.mkdir(parents=True, exist_ok=True)
            store.atomic(path, data)
        require(path.is_file(), "Choose an existing Markdown file.")
        markdown(path.read_bytes().decode("utf-8"))
        state.setdefault("mapped", []).append(name)
        store.save(state)
        return dict(path=name)
    require(name in names and path.is_file(), "Missing document. Restore it from your backup.")
    data = path.read_bytes()
    if action == "save":
        require(q["hash"] == digest(data), "Changed outside this editor. Copy your draft before reloading.")
        normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        updated = markdown(q["text"])
        if updated != normalized:
            mode = path.stat().st_mode & 0o777
            require(not mode & 0o133 and mode & 0o200, "Use your usual editor for protected files.")
            if b"\r" in data:
                require(data == normalized.replace(b"\n", b"\r\n"), "Use your usual editor for mixed line endings.")
                updated = markdown(q["text"].replace("\n", "\r\n"))
            store.atomic(path, updated, replace=True, mode=mode)
            data = updated
    return dict(path=name, text=data.decode("utf-8"), hash=digest(data))


def view():
    root = str(Path.cwd())
    location = store.location()
    if not location.exists():
        require(not store.MARKER.parent.exists(), store.RECOVER)
        return dict(root=root, setup="new")
    if not store.load()["ready"]:
        return dict(root=root, setup="resume")
    with locked() as state:
        docs = list(dict.fromkeys(project.documents(state)))
        purpose = ""
        for name in docs:
            if Path(name).name.lower() == "purpose.md":
                try:
                    text = document(state, name)["text"]
                    purpose = next((s.strip() for s in text.splitlines() if s.strip() and not s.startswith("#")), "")
                except (OSError, ValueError, Refusal):
                    pass
                break
        decisions = [project.review(state, key) for key in state["choices"]]
        return dict(paused=project.held(state) or any(d["renewal_required"] for d in decisions),
                    advice_paused=project.held(state), root=root, custody=str(location), name=state["name"], purpose=purpose,
                    documents=docs, product=project.product(state), events=state["events"],
                    strict=project.renewal_enabled(state),
                    decisions=decisions, sources=sources.inventory(state), foundation=foundation.notebook(state),
                    adviser=advice.manage(state, SimpleNamespace(op="list")))


def dispatch(q, present):
    action = q["action"]
    require(isinstance(action, str) and all(type(v) in (str, bool) for v in q.values()), "Invalid request.")
    if action in ("apply", "save", "commit", "resolve", "renew", "send", "release", "import", "read", "withdraw"):
        require(q.get("ack") is True, "Explicit confirmation required.")
    if action == "interaction":
        return interaction.update(q)
    if action == "voice":
        return interaction.voice(q)
    if action == "open-project":
        return sources.choose_project()
    if action == "classify":
        return sources.classify_selection(q)
    if action in ("browse", "inspect-source", "save-sources", "edit-source"):
        with locked() as state:
            return sources.dispatch(state, q)
    if action == "guide":
        name = q["name"]
        require(name in ("authority-and-scope", "design-intelligence", "design-principles"), "Unknown guide.")
        guide = resources.files("odgi").joinpath("docs").joinpath("practice").joinpath(name + ".md")
        if not guide.is_file():
            guide = Path(__file__).resolve().parent.parent / "docs" / "practice" / (name + ".md")
        return dict(text=guide.read_text(encoding="utf-8"))
    if action == "state":
        return view()
    if action in ("note", "outcome", "outline", "propose", "fork"):
        with locked() as state:
            if action in ("note", "outcome", "fork"):
                return foundation.write(state, q)
            return foundation.propose(state, q)
    if action in ("plan", "apply"):
        return setup(q)
    if action in ("create", "map", "open", "save"):
        with locked() as state:
            return document(state, q["path"], action, q)
    if action in ("add", "revise", "challenge", "resolve", "renew", "commit", "attach"):
        with locked() as state:
            a = SimpleNamespace(cmd="evidence" if action == "attach" else "decision", op=action, id=q["id"])
            if action == "add":
                require(q["principle"] in project.documents(state), "Map the principle first.")
                a.principle = q["principle"]
            if action in ("revise", "attach"):
                require(project.review(state, a.id)["revision"] == q["at"], "Stale view. Refresh before changing this proposal.")
            if action == "attach":
                regular(q["file"])
            for field in ("choice", "reason", "file", "at", "objection", "disposition"):
                setattr(a, field, q.get(field, ""))
            return project.decide(state, a)
    if action == "inspect":
        with locked() as state:
            decision = project.review(state, q["id"])
            name = q["path"]
            require(name in decision["evidence"], "Choose an attached file.")
            path = regular(name)
            require(path.suffix.lower() in (".md", ".txt", ".csv", ".json", ".log"),
                    "Open this format in a trusted external viewer.")
            data = path.read_bytes()
            require(digest(data) == q["hash"], "The file changed. Refresh to review.")
            return dict(text=data.decode("utf-8"))
    if action == "rule":
        require(q.get("ack") is True and q["expected"].strip(), "Review the expected observation.")
        regular(q["file"])
        return project.run(SimpleNamespace(cmd="check", set=[q["file"], q["expected"]]))
    if action == "journal":
        return project.run(SimpleNamespace(cmd="history", markdown=True))
    if action == "configure":
        provider = q["provider"]
        require(provider in ("off", "fiction", "ollama"), "Use a local provider.")
        local = provider == "ollama"
        return project.run(SimpleNamespace(cmd="adviser", op="configure", provider=provider,
                           model=q["model"] if local else None, timeout=60, use_key=False,
                           direct=local and q.get("direct") is True, url=OLLAMA if local else None))
    if action in ("prepare", "send", "cancel"):
        a = SimpleNamespace(op=action, id=q.get("id"), question=q.get("question"), authorize=q.get("authorize"))
        if q.get("selection") and action != "cancel":
            a.id = q["selection"]
            return advice.turn(a, project.held, sources.context, present=present, local_only=True, research=True)
        return advice.turn(a, project.held, project.review, present=present, local_only=True)
    if action in ("preview", "release"):
        auth = q["authorize"] if action == "release" else None
        result = project.run(SimpleNamespace(cmd="export", id=q["id"], audience=q["audience"],
                             purpose=q["purpose"], authorize=auth, snapshot=None))
        return dict(bytes=result.decode()) if isinstance(result, bytes) else result
    if action in ("import", "read", "withdraw"):
        with locked() as state:
            a = SimpleNamespace(cmd=action, purpose=q["purpose"], source=q["source"],
                                sha256=q["hash"], authorize=q["hash"])
            return project.disclose(state, a, received=q["packet"].encode("utf-8"))
    raise Refusal("Unknown action.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, media="application/json", code=200):
        raw = data if isinstance(data, bytes) else encode(data)
        self.send_response(code)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; "
                         "img-src data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get_all("Host") != [self.server.host] or self.path not in ASSETS:
            return self.reply({}, code=403)
        asset, media = ASSETS[self.path]
        data = resources.files("odgi").joinpath("web").joinpath(asset).read_bytes()
        self.reply(data, media)

    def do_POST(self):
        if (self.path != "/api" or self.headers.get_all("Host") != [self.server.host]
                or self.headers.get_all("Origin") != ["http://" + self.server.host]
                or self.headers.get_all("Content-Type") != ["application/json"]
                or self.headers.get_all("X-Session") != [self.server.key]
                or "Transfer-Encoding" in self.headers):
            return self.reply({}, code=403)
        try:
            length, = self.headers.get_all("Content-Length", [])
            require(0 < int(length) <= 18 * 1024 * 1024, "Choose a smaller file.")
            q = json.loads(self.rfile.read(int(length)).decode(), object_pairs_hook=starter.unique)
            require(isinstance(q, dict), "Expected an action.")
            if q.get("action") not in ("inspect-source", "save-sources"):
                require(int(length) <= 1048576, "Choose a smaller file.")
            result = dispatch(q, self.reply)
            if result is not None:
                self.reply(result)
        except Refusal as exc:
            self.reply(dict(error=str(exc)), code=409)
        except (KeyError, TypeError, AttributeError, ValueError, RuntimeError, OSError):
            self.reply(dict(error="Check inputs, permissions and custody. Inspect the project before retrying."), code=400)


class LocalServer(ThreadingHTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(10)
        return sock, addr


def serve(a):
    store.location()
    require(0 <= a.port <= 65535, "Choose a valid port.")
    with LocalServer(("127.0.0.1", a.port), Handler) as server:
        server.host = f"127.0.0.1:{server.server_port}"
        server.key = secrets.token_hex(32)
        url = f"http://{server.host}/#{server.key}"
        print("Private session (keep this link local). Ctrl+C stops the server.", flush=True)
        print(url, flush=True)
        if not a.no_open:
            webbrowser.open(url)
        server.serve_forever()
