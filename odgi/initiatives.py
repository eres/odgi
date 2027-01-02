"""Private working context around native Product DGFs. No decision or disclosure authority."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import fcntl
import json
import multiprocessing
import os
from pathlib import Path
import re
import secrets
import subprocess
from types import SimpleNamespace

from . import dgf, memory, project, recovery, store, turn_context
from .store import digest, encode, require
from .experience import local as experience_local

TYPES = ["Feature", "Case Study", "Redesign", "Research", "Experiment", "Improvement", "Other"]
FIELDS = ("intent audience scope requirements decisions exceptions acceptance evaluation learning humanApproval").split()


def uid():
    return secrets.token_hex(12)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def string(value, size=16000, optional=False):
    require(isinstance(value, str) and len(value) <= size and "\0" not in value and
            (optional or value.strip()), "Revisa el texto y su longitud.")
    value.encode()
    return value


def context(name):
    return dict(name=name, version=0, drafts={}, messages=[], annotations=[], artifacts={},
                sources=[], briefs=[], updates=[], layout={})


def revision(text, author):
    return dict(text=string(text, 200000), revision=digest(text.encode()), author=author, date=now())


def native(root, create=None, packet=None):
    # Only the dedicated worker changes cwd. Never import code from a product.
    os.umask(0o077)
    os.chdir(root)
    if create:
        store.initialize(create[0], {})
    with store.locked() as state:
        if create:
            dgf.run(state, SimpleNamespace(op="init", scope="product", name=create[1]), project.review)
        if packet is not None:
            dgf.run(state, SimpleNamespace(op="adopt", mode="reference", previous=None),
                    project.review, packet=packet)
        listing = dgf.run(state, SimpleNamespace(op="list", search=""), project.review)
        require(listing["scope"] == "product", "Elige un Product DGF.")
        rows = [r for r in memory.native_rows(state) if r["current"]]
        identity = digest(encode([state["token"], state["binding"]]))
        return dict(id=state["name"], name=listing["name"], identity=identity,
                    held=project.held(state), rows=rows)


def discover(root):
    """Names only. A second, explicit selection authorizes each file."""
    found = []
    for folder, dirs, files in os.walk(root):
        path = Path(folder)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and
                         d not in ("vendor", "node_modules", "build", "dist", "venv") and
                         (path != root or d.lower() in ("docs", "governance", "design", "dgf", "ux", *recovery.CONTENT)))
        if len(path.relative_to(root).parts) >= 4:
            dirs.clear()
        for name in sorted(files):
            file = path / name
            if not name.startswith(".") and file.suffix.lower() in recovery.DOCUMENTS and (
                    file.resolve() == file and file.is_file() and file.stat().st_size <= 200000):
                found.append(file.relative_to(root).as_posix())
                if len(found) == 500:
                    return found
    return found


IMAGES = ("image/jpeg", "image/png", "image/webp")


def local_bytes(path, limit):
    require(path.resolve() == path and path.is_file() and path.stat().st_size <= limit,
            "Fuente no disponible.")
    return path.read_bytes()


def read_pin(pin):
    path = Path(pin["root"]) / pin["source"]
    require(not Path(pin["source"]).is_absolute() and ".." not in Path(pin["source"]).parts,
            "Ruta no permitida.")
    if "commit" in pin:
        require(re.fullmatch("[0-9a-f]{40,64}", pin["commit"]), "Revisión no válida.")
        raw = subprocess.check_output(
            ["git", "--no-replace-objects", "cat-file", "blob", pin["commit"] + ":" + pin["source"]],
            cwd=pin["root"], env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"),
            timeout=6, stderr=subprocess.DEVNULL)
    else:
        raw = local_bytes(path, 8000000 if pin.get("media") in IMAGES else 200000)
    require(digest(raw) == pin["revision"], "La fuente cambió. Revisa la referencia antes de usarla.")
    if pin.get("media") in IMAGES:
        import base64
        return "data:" + pin["media"] + ";base64," + base64.b64encode(raw).decode()
    return raw.decode("utf-8")


def public(pin):
    return {k: v for k, v in pin.items() if k != "root"}


def working_view(context):
    return {key: value for key, value in context.items() if key not in ("experience", "experienceHistory", "serviceBindings")}


def refs(pins):
    return [dict(id=p["id"], revision=p["revision"]) for p in pins]


class Library:
    def __init__(self, allowed=()):
        self.home = Path.home().resolve() / ".odgi-workspace"
        self.home.mkdir(mode=0o700, exist_ok=True)
        store.owned(self.home, True)
        self.path = self.home / "workspace.json"
        self.allowed = [p.resolve(strict=True) for p in allowed]
        self.pool = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))

    def close(self):
        self.pool.shutdown()

    def call(self, q):
        with (self.home / "workspace.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            db = dict(schema=1, active=[], products={})
            if self.path.exists():
                store.owned(self.path)
                db = json.loads(self.path.read_bytes())
                require(db["schema"] == 1, "Versión incompatible. Conserva el original.")
            before = encode(db)
            result = self.dispatch(db, q)
            if before != encode(db):
                store.atomic(self.path, encode(db), replace=self.path.exists())
            return result

    def root(self, index):
        require(type(index) is int and 0 <= index < len(self.allowed), "Autoriza la carpeta al iniciar.")
        return self.allowed[index]

    def add(self, products, q):
        name = string(q["name"], 120).strip()
        folder = self.root(q["folder"]) if q.get("folder") is not None else None
        require(not any(p["name"].casefold() == name.casefold() or
                        (folder and str(folder) in (p["folder"], p["root"])) for p in products.values()),
                "El producto ya existe.")
        pins = []
        if folder:
            options = discover(folder)
            for path in q.get("files", []):
                require(path in options, "Revisa los documentos descubiertos.")
                raw = local_bytes(folder / path, 200000)
                raw.decode("utf-8")
                pins.append(dict(id=uid(), source=path, root=str(folder), revision=digest(raw),
                                 scope="product", status="Referencia por verificar"))
        if folder and (folder / ".odgi").exists():
            root = folder
            info = self.pool.submit(native, root).result()
        else:
            key = "p-" + uid()
            root = self.home / key
            root.mkdir(mode=0o700)
            info = self.pool.submit(native, root, (key, name)).result()
        key = info["id"]
        require(key not in products and all(info["name"].casefold() != x["name"].casefold()
                                            for x in products.values()), "El producto ya está vinculado.")
        products[key] = dict(name=info["name"], root=str(root), identity=info["identity"],
                             folder=str(folder) if folder else None, pins=pins,
                             contexts={"product": context("Conversación del producto")})
        return [key, "product"]

    def links(self, product, initiative):
        # External grants are operator-managed. Removing one revokes subsequent reads.
        file = self.home / "links.json"
        if not file.exists():
            return []
        store.owned(file)
        links = json.loads(file.read_bytes()).get(product, {})
        common = links.get("product", [])
        related = links.get(initiative, []) if initiative != "product" else []
        require(all(r["scope"] == "product" for r in common) and
                all(r["scope"] == "related" for r in related), "Revisa el alcance de las fuentes.")
        return common + related

    def dispatch(self, db, q):
        products, op = db["products"], q["action"]
        index = dict(products={k: p["name"] for k, p in products.items()},
                     folders=[p.name for p in self.allowed], types=TYPES, layers=list(dgf.LAYERS))
        if op == "discover":
            root = self.root(q["folder"])
            return dict(files=discover(root), native=(root / ".odgi").exists())
        if op == "product":
            db["active"] = self.add(products, q)
            return self.dispatch(db, dict(action="open"))
        if not products:
            require(op == "open", "Crea un producto.")
            return index
        key, iid = q.get("at", db["active"])
        require(key in products, "Producto desconocido.")
        p = products[key]
        contexts = p["contexts"]
        require(iid in contexts, "Iniciativa desconocida.")
        c = contexts[iid]
        if op == "scope":
            return {}
        if op == "draft":
            return self.edit(c, q)
        if op in ("experience", "experienceSettings", "experienceRecord", "serviceScope", "serviceBind"):
            info = self.pool.submit(native, p["root"]).result()
            require(info["identity"] == p["identity"], "Verifica la identidad del producto.")
            if op == "serviceScope" or op == "serviceBind":
                return self.service_scope(p, c, q)
            return experience_local(self, p, c, key, iid, q)
        external = p["pins"] + self.links(key, iid)
        require(len({r["id"] for r in external}) == len(external) and
                not any(r["id"].startswith("native:") for r in external), "Revisa los identificadores.")
        info = self.pool.submit(native, p["root"]).result()
        require(info["identity"] == p["identity"], "Verifica la identidad del producto.")
        if op == "source":
            pin = next((r for r in external if r["id"] == q["id"] and r["revision"] == q["revision"]), None)
            require(pin, "Sin acceso a esa fuente.")
            return dict(text=read_pin(pin))
        if op == "reference":
            require(isinstance(q["packet"], dict), "Revisa el paquete.")
            require(iid == "product" and q.get("confirm") is True, "Confirma la referencia.")
            self.pool.submit(native, p["root"], None, q["packet"]).result()
            return self.dispatch(db, dict(action="open", at=[key, iid]))
        pins = [public(r) for r in external] + [dict(r, id="native:" + r["id"]) for r in info["rows"]]
        governing = [r for r in pins if r["scope"] in ("global", "product")]
        if op in ("suggest", "recover"):
            # No sibling or related grants. Only explicitly adopted files may be
            # reread at a newer revision, without changing the original pins.
            inputs = [dict(r) for r in external if r["scope"] == "product"]
            if q.get("recheck") is True:
                for r in inputs[:recovery.LIMIT]:
                    if r in p["pins"]:
                        try:
                            raw = local_bytes(Path(r["root"]) / r["source"], 200000)
                        except (OSError, RuntimeError, store.Refusal):
                            continue
                        if digest(raw) != r["revision"]:
                            r.update(revision=digest(raw), status="Cambió desde la adopción")
            inputs.extend(r for r in pins if r["id"].startswith("native:"))
            result = recovery.discover(p, inputs, read_pin)
            if op == "suggest":
                return result
            return self.recover(db, key, q, result["candidates"])
        if op == "options":
            return {k: dict(label=v["label"], local=v["local"], size=len(v["text"]))
                    for k, v in turn_context.options(c, pins).items()}
        if op == "initiative":
            require(iid == "product" and q["type"] in TYPES, "Elige el producto y el tipo.")
            name = string(q["name"], 120).strip()
            require(all(recovery.identity(x["name"]) != recovery.identity(name) for x in contexts.values()),
                    "Ya existe una conversación con ese nombre.")
            new = uid()
            child = contexts[new] = context(name)
            brief = dict.fromkeys(FIELDS, "")
            brief.update(schema=1, id=new, name=name, product=key, type=q["type"], status="In Progress",
                         intent=string(q.get("intent", ""), optional=True), governance=refs(governing),
                         evidence=[], related=[], date=now())
            child["briefs"].append(brief)
            if q.get("evidence"):
                self.attach(child, q["evidence"])
            return self.dispatch(db, dict(action="open", at=[key, new]))
        if op == "open":
            db["active"] = [key, iid]
            return dict(index, at=db["active"], contexts={i: x["name"] for i, x in contexts.items()},
                        work=working_view(c), pins=pins, held=info["held"])
        if op == "answer":
            require(not info["held"], "Hay objeciones pendientes.")
        if op == "ask":
            require(not info["held"] and c["messages"] and c["messages"][-1]["author"] == "human"
                    and q["version"] == c["version"], "Revisa la conversación y las objeciones.")
            previous = c["messages"][-2] if len(c["messages"]) > 1 else {}
            selection = c["messages"][-1].get("context", {})
            available = turn_context.options(dict(c, messages=c["messages"][:-1]), pins) if selection else {}
            require(all(k in available for k in selection), "El contexto cambió. Vuelve a seleccionarlo.")
            return dict(localOnly=c.get("localOnly", False), text=c["messages"][-1]["text"], pins=pins,
                        recovery=recovery.current(p, c, iid),
                        name=p["name"] + " / " + c["name"], previous=previous,
                        items=[dict(available[k], local=available[k]["local"] or v == "local")
                               for k, v in selection.items()],
                        activity=[f'{a["name"]} · v{len(a["versions"])}' +
                                  (" · edición pendiente" if k in c["drafts"] else "")
                                  for k, a in c["artifacts"].items()] +
                                 ["Propuesta pendiente · " + x["fields"]["lesson"] for x in c.get("proposals", [])
                                  if x["status"] == "pending"] +
                                 ["Anotación · " + x["text"] for x in c["annotations"][-2:]],
                        brief=c["briefs"][-1] if c["briefs"] else {},
                        preference=c.get("preferences", [{}])[-1].get("text", ""))
        return self.edit(c, q, pins)

    @staticmethod
    def service_scope(product, context, q):
        bindings = context.get("serviceBindings", {})
        version = digest(encode(bindings))
        if q["action"] == "serviceBind":
            provider = q["provider"]
            require(provider in ("github", "vercel") and q.get("serviceVersion") == version,
                    "La vinculación cambió. Vuelve a abrir la configuración.")
            bindings = bindings.copy()
            if q["item"] is None:
                bindings.pop(provider, None)
            else:
                bindings[provider] = q["item"]
            github, vercel = bindings.get("github"), bindings.get("vercel")
            require(not (github and vercel and github["name"].lower() != vercel["repo"].lower()),
                    "El proyecto Vercel debe corresponder al repositorio autorizado.")
            context["serviceBindings"] = bindings
            version = digest(encode(bindings))
        return dict(bindings=bindings, serviceVersion=version, context=context["name"],
                    productBindings=product["contexts"]["product"].get("serviceBindings", {}))

    def recover(self, db, key, q, candidates):
        product = db["products"][key]
        contexts = product["contexts"]
        row = next((x for x in candidates if x["key"] == q["key"]), None)
        require(row and row["revision"] == q["revision"] and row["state"] == q["state"],
                "La sugerencia cambió. Revisa de nuevo.")
        action = q["choice"]
        saved = product.setdefault("discovery", {})
        if action in ("ignore", "later", "restore"):
            require(not row["target"], "Ya está vinculada.")
            saved[row["key"]] = dict(revision=row["revision"], state=action if action != "restore" else "new")
            return {}
        if action == "create":
            require(not row["matches"] and not row["target"], "Revisa la iniciativa existente.")
            opened = self.dispatch(db, dict(action="initiative", at=[key, "product"], name=row["name"],
                                            type=q["type"], intent=row["objective"]))
            target = opened["at"][1]
            brief = contexts[target]["briefs"][0]
            brief.update(status=string(q["status"], 120), evidence=refs(row["sources"]))
            contexts[target]["messages"].append(revision(
                "Trabajo recuperado · " + row["objective"] +
                "\nRevisa las fuentes y decisiones en Actividad. Pendientes · " +
                ("\n".join(row["pending"]) or "por confirmar"), "recovery"))
        else:
            target = q["target"]
            require(target != "product" and target in contexts, "Elige una iniciativa de este producto.")
            if action == "refresh":
                require(target == row["target"], "Revisa el vínculo.")
                if row["state"] == "linked":
                    return dict(at=[key, target])
            else:
                require(action == "link" and not row["target"], "Revisa el vínculo.")
        child = contexts[target]
        previous = saved.get(row["key"], {})
        artifact = previous.get("artifact") or uid()
        item = child["artifacts"].setdefault(artifact, dict(name="Recuperación · " + row["name"], versions=[], snapshot=True))
        item["versions"].append(revision(row["summary"], "recovery"))
        child["updates"].append(dict(id=artifact, date=now(), event="Recuperación"))
        child["localOnly"] = True
        child["version"] += 1
        saved[row["key"]] = dict(state="linked", target=target, revision=row["revision"], artifact=artifact)
        return dict(at=[key, target])

    @staticmethod
    def attach(c, item):
        source = dict(id=uid(), name=string(item["name"], 200), **revision(item["text"], "attachment"))
        c["sources"].append(source)
        if c["briefs"]:
            b = c["briefs"][-1]
            c["briefs"].append(dict(b, evidence=b["evidence"] + refs([source]), date=now()))

    def edit(self, c, q, pins=()):
        require(q["version"] == c["version"], "Cambio en otra sesión. Copia tu texto antes de recargar.")
        op = q["action"]
        if op == "draft":
            slot = q["slot"]
            require(slot == "idea" or (slot in c["artifacts"] and not c["artifacts"][slot].get("snapshot")),
                    "Borrador desconocido o de solo lectura.")
            text = string(q["text"], 200000, True)
            view = q["view"]
            require(len(view) == 4 and all(type(i) is int and i >= 0 for i in view[:3])
                    and view[3] in ("forward", "backward", "none"), "Selección no válida.")
            c["drafts"][slot] = dict(text=text, view=view)
        elif op == "layout":
            layout = q["layout"]
            require(isinstance(layout, dict) and set(layout) <= {
                "order", "mode", "nav", "side", "hideSide", "hideNav", "hideTalk"
            } and layout.get("order") in ("nav talk side", "nav side talk", "talk side nav", "side talk nav")
                and layout.get("mode") in ("split", "expand", "full")
                and all(type(layout.get(k)) is int and 1 <= layout[k] <= 20000 for k in ("nav", "side"))
                and all(type(layout[k]) is bool for k in layout if k.startswith("hide")),
                "Distribución inválida.")
            c["layout"] = layout
        elif op in ("send", "answer"):
            if op == "send":
                msg = revision(c["drafts"].pop("idea")["text"], "human")
                selected = q.get("context", {})
                require(type(selected) is dict and len(selected) <= 8, "Revisa el contexto.")
                if selected:
                    available = turn_context.options(c, pins)
                    require(all(k in available and v in ("local", "review") for k, v in selected.items())
                            and sum(len(available[k]["text"]) for k in selected) <= 10000,
                            "Contexto cambiado o demasiado largo. Revisa la selección.")
                    msg["context"] = selected
                msg["sources"] = refs([s for s in c["sources"] if s["id"] in q.get("sources", [])])
            else:
                meta = q["meta"]
                msg = dict(revision(q["reply"], "native" if meta["provider"] == "native" else "model"), route=meta)
            c["messages"].append(msg)
        elif op == "remember":
            c.setdefault("preferences", []).append(revision(string(q["text"], 500), "human"))
        elif op == "attach":
            self.attach(c, q)
        elif op == "artifact":
            key = uid()
            c["artifacts"][key] = dict(name=string(q["name"], 140), versions=[revision(q["text"], "human")])
            c["updates"].append(dict(id=key, date=now(), event="Creación"))
        elif op == "save":
            item = c["artifacts"][q["id"]]
            row = revision(c["drafts"].pop(q["id"])["text"], "human")
            require(row["text"] != item["versions"][-1]["text"], "No hay cambios.")
            item["versions"].append(row)
            c["updates"].append(dict(id=q["id"], date=now(), event="Revisión"))
        elif op == "annotate":
            item = c["artifacts"][q["id"]]
            require(type(q["index"]) is int and 0 <= q["index"] < len(item["versions"]), "Revisión no válida.")
            row = item["versions"][q["index"]]
            require(row["revision"] == q["revision"] and q["quote"] in row["text"], "Revisa la selección.")
            c["annotations"].append(dict(id=q["id"], index=q["index"], revision=q["revision"],
                                         quote=string(q["quote"], 8000, True), text=string(q["text"]), date=now()))
        elif op == "learning":
            # Store a review request in the initiative only. Nothing leaves this scope.
            b = c["briefs"][-1]
            fields = {name: string(q["fields"][name], 8192) for name in dgf.LAYERS["learning"].split()}
            require(q["target"] in ("product", "global"), "Elige un destino.")
            case = dict(id=b["id"], revision=digest(encode(b)), version=len(c["briefs"]))
            candidate = dict(id=uid(), target=q["target"], status="pending", fields=fields,
                             memory=case, date=now())
            c.setdefault("proposals", []).append(candidate)
            c["briefs"].append(dict(b, learning=fields["lesson"], date=now()))
        elif op == "brief":
            b = c["briefs"][-1]
            field = q["field"]
            require(field in FIELDS + ["status", "governance"], "Campo protegido.")
            value = refs([r for r in pins if r["scope"] in ("product", "global")]) if field == "governance" else string(q["text"], optional=True)
            c["briefs"].append(dict(b, **{field: value}, date=now()))
        else:
            raise ValueError
        c["version"] += 1
        return dict(version=c["version"]) if op == "draft" else dict(work=working_view(c))
