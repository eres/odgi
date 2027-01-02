"""Workspace routing policy and private usage records. No model can write policy."""
from datetime import datetime, timezone
from contextlib import contextmanager
import fcntl
import json
import re
import secrets
import time

from . import chatgpt, classification, credentials, providers, store, turn_context
from .store import require

MODES = ("native", "auto", "local", "economy", "advanced", "manual")
PRIVACY = ("local", "ask", "approved")
NATIVE = "Inteligencia nativa"
EXTERNAL = (*providers.KEYS, "chatgpt")
PROVIDERS = (*providers.HOSTS, "chatgpt")
DEFAULT_BILLING = "chatgpt"
CONSUMPTION = dict(native="local", ollama="local", chatgpt="plan", openai="api", vercel="api")


def defaults(local):
    return dict(mode="auto" if local else "native", privacy="local", approved=[], daily=0, tokens=1024)


def validate(p):
    fields = defaults(False).keys()
    require(type(p) is dict and fields <= p.keys() <= fields | {"billing"}
            and p["mode"] in MODES[:-1] and p["privacy"] in PRIVACY
            and p.get("billing", DEFAULT_BILLING) in (*EXTERNAL, "local", "api")
            and type(p["approved"]) is list and all(a in EXTERNAL for a in p["approved"])
            and type(p["daily"]) is int and 0 <= p["daily"] <= 1000
            and type(p["tokens"]) is int and 128 <= p["tokens"] <= 8192, "Revisa preferencias y límites.")
    billing = p.get("billing", DEFAULT_BILLING)
    # The former API preference did not choose which account would be billed.
    return dict(p, billing="local" if billing == "api" else billing)


def effective(product, scope):
    # An initiative may tighten the product ceiling. Neither inherits a release by default.
    return dict(mode=scope["mode"], billing=scope.get("billing", DEFAULT_BILLING),
                privacy=min(product["privacy"], scope["privacy"], key=PRIVACY.index),
                approved=sorted(set(product["approved"]) & set(scope["approved"])),
                daily=min(product["daily"], scope["daily"]), tokens=min(product["tokens"], scope["tokens"]))


def native(context, task):
    if task == "navigation":
        query = classification.normalize(context["text"])
        for name, pattern in {"brief": "brief", "settings": "ajustes|settings",
                              "memory": "memoria|memory", "sources": "fuentes|sources"}.items():
            if re.search(r"\b(" + pattern + r")\b", query) and (name != "brief" or context["brief"]):
                return "Abriendo la vista solicitada.", name
        return "Elige Brief, Ajustes, Design Memory o Fuentes.", None
    if task != "memory_retrieval":
        return None, None
    b = context["brief"]
    rows = []
    if b:
        rows.extend(f"{k} · {b[k]}" for k in ("intent", "decisions", "exceptions", "learning") if b[k])
    if context["preference"]:
        rows.append(context["preference"])
    for pin in context["pins"]:
        if pin["id"].startswith("native:"):
            fields = json.dumps(pin["fields"], ensure_ascii=False)
            rows.append(f'{pin["id"]} · {pin["status"]} · {pin["revision"][:8]} · {fields}')
        else:
            rows.append(f'{pin["id"]} · {pin["source"]} · {pin["status"]} · {pin["revision"][:8]}')
    terms = set(re.findall(r"[\w-]{3,}", classification.normalize(context["text"])))
    def relevance(row):
        normalized = classification.normalize(row)
        return (normalized.split(" · ", 1)[0] in terms, sum(t in normalized for t in terms))

    rows.sort(key=relevance, reverse=True)
    return ("\n".join(r[:800] for r in rows[:5]) or "Aún no hay decisiones o referencias en este contexto."), None


def model_key(provider, model):
    if provider == "ollama":
        return "ollama/" + model
    if provider == "vercel":
        model = model.removeprefix("openai/")
    return "openai/" + model


def preferred(models, favorites):
    return [m for m in models if (m["provider"], m["id"]) in favorites] or models


def choose(models, task, mode, manual, favorites=()):
    if task == "visual_analysis":
        models = [m for m in models if m.get("vision")]
    if mode == "manual":
        chosen = next((m for m in models if [m["provider"], m["id"]] == manual), None)
        require(chosen, "Modelo desactivado, sin verificar o fuera de los límites de este contexto.")
        return chosen, "Selección manual"
    local_models = preferred([m for m in models if m["provider"] == "ollama"], favorites)
    local = local_models[0] if local_models else None
    if mode in ("economy", "advanced"):
        profile = mode
    elif task == "complex_reasoning":
        profile = "complex"
    elif task in ("editorial_writing", "visual_analysis"):
        profile = "editorial"
    elif task in classification.DIFFICULT:
        profile = "daily"
    else:
        if local:
            return local, "Tarea sencilla en el equipo"
        profile = "daily"
    subscription = [m for m in models if m["provider"] == "chatgpt"]
    if subscription:
        ranked = [m for m in subscription if profile in m["rank"]] or subscription
        return min(preferred(ranked, favorites), key=lambda m: m["rank"].get(profile, 999)), "Plan de ChatGPT"
    candidates = [m for m in models if profile in m.get("rank", {}) and m.get("rates")]
    if candidates:
        best = min(preferred(candidates, favorites), key=lambda m: (m["rank"][profile], m["rates"], m["provider"]))
        return best, {"economy":"Tarifa económica", "editorial":"Redacción y análisis visual",
                      "daily":"Trabajo cotidiano", "complex":"Razonamiento complejo",
                      "advanced":"Prioridad a la capacidad de razonamiento"}[profile]
    return local, "Alternativa local limitada"


def reasoning(model, task, mode):
    deep = task in classification.DIFFICULT or mode == "advanced"
    if model["provider"] == "ollama":
        level = "on" if deep and mode != "economy" else "off"
    else:
        level = "high" if mode == "advanced" else "medium" if deep and mode != "economy" else "low"
    return level if level in model["efforts"] else None


def estimate(model, counts):
    if model["provider"] != "openai" or None in counts.values():
        return None
    a, b = model["rates"]
    return round((counts["input"] * a + counts["output"] * b) / 1_000_000, 8)


class Router:
    def __init__(self, library, allowed, ollama_origins=()):
        self.library, self.allowed = library, allowed
        self.path = library.home / "intelligence.json"
        self.vault = credentials.Vault(store.digest(str(library.home).encode()))
        self.chatgpt = chatgpt.Session(self.vault)
        self.origins = list(dict.fromkeys((providers.HOSTS["ollama"], *ollama_origins)))
        self.seen_revision = None
        self.registry = {}
        self.pending = {}
        self.keys = {}

    def probe(self, provider, secret=None, origin=None):
        entry = dict(status="unavailable", models=[], excluded={}, generated=[], checks={})
        key = None
        try:
            if provider != "ollama":
                source = self.db["credentials"].get(provider)
                if secret is not None:
                    key = secret.strip() if isinstance(secret, str) else None
                elif source == "managed":
                    key = self.vault.access(providers.KEYS[provider])
                elif source is None:
                    key = providers.credential(provider)
                if secret is None and not key:
                    raise providers.Failure("missing")
                if not providers.valid_key(key):
                    raise providers.Failure("invalid")
            options = dict(checks=entry["checks"]) if key else {}
            if origin and origin != providers.HOSTS["ollama"]:
                options["origin"] = origin
            models = providers.discover(provider, key, self.allowed, entry["excluded"], **options)
            entry["models"] = models
            if entry["checks"].get("consumption") == "budget":
                entry["status"] = "budget"
            else:
                entry["status"] = "verified" if models else "catalog"
        except providers.ERRORS as e:
            entry["status"] = providers.failure_status(e)
        return entry, key

    def publish(self, provider, entry, key):
        self.keys.pop(provider, None)
        self.registry[provider] = entry
        if key and entry["status"] == "verified":
            self.keys[provider] = key

    def clear_approvals(self, provider):
        for prefs in self.db["scopes"].values():
            prefs["approved"] = [p for p in prefs["approved"] if p != provider]

    def change_provider(self, q, provider):
        action = q["action"]
        enabled, sources = self.db["enabled"], self.db["credentials"]
        local = provider == "ollama"
        if action == "disconnect":
            self.db["selected"].pop(provider, None)
            self.keys.pop(provider, None)
            self.registry.pop(provider, None)
            if provider in enabled:
                enabled.remove(provider)
            self.clear_approvals(provider)
            if local:
                self.db["ollama_detection"] = False
                self.db.pop("ollama_origin", None)
            elif sources.get(provider) in ("managed", "deleting"):
                # Revoke routing durably before touching the vault. Retain a retry state on failure.
                sources[provider] = "deleting"
                self.save()
                try:
                    self.vault.access(providers.KEYS[provider], "remove")
                except credentials.Unavailable:
                    return "storage"
            if not local:
                sources[provider] = "disabled"
            return None

        secret = q.get("credential")
        origin = q.get("origin", self.db.get("ollama_origin", self.origins[0])) if local else None
        require(not local or origin in self.origins, "Elige una instancia de Ollama autorizada.")
        entry, key = self.probe(provider, secret, origin)
        status = entry["status"]
        working = self.registry.get(provider, {}).get("status") == "verified" and provider in enabled
        replace_blocked = secret is not None and working and status != "verified"
        if (replace_blocked or status not in ("verified", "budget", "catalog")
                or (status == "budget" and entry["checks"].get("consumption") != "budget")):
            # A failed update leaves the working connection available.
            if provider not in enabled or (secret is None and (not local or origin == self.db.get("ollama_origin", self.origins[0]))):
                self.publish(provider, entry, None)
            return status
        if secret is not None:
            # An API key can point to a different team. Require a new disclosure approval.
            old_source = sources.get(provider)
            self.clear_approvals(provider)
            sources[provider] = "managed"
            self.save()
            try:
                self.vault.access(providers.KEYS[provider], "set", key)
            except credentials.Unavailable:
                if old_source is None:
                    sources.pop(provider)
                else:
                    sources[provider] = old_source
                return "storage"
        if local:
            if self.db.get("ollama_origin", self.origins[0]) != origin:
                self.db["selected"].pop(provider, None)
            self.db["ollama_origin"] = origin
            self.db["ollama_detection"] = True
        self.publish(provider, entry, key)
        if provider not in enabled:
            enabled.append(provider)
        return None

    def plan_catalog(self):
        entry = dict(status="sign_in", models=[], generated=[])
        config = self.db["chatgpt"]
        try:
            blocked = config.get("blocks", {}).get(config.get("active"))
            if blocked:
                raise providers.Failure(blocked)
            token = self.chatgpt.access(config.get("active"))
            entry["models"] = chatgpt.model_catalog(token)
            entry["status"] = "verified" if entry["models"] else "catalog"
        except providers.ERRORS as error:
            entry["status"] = providers.failure_status(error)
        self.registry["chatgpt"] = entry

    def change_chatgpt(self, action):
        config = self.db["chatgpt"]
        if action == "verify":
            require("chatgpt" in self.db["enabled"], "Inicia sesión con ChatGPT primero.")
            blocks = config.setdefault("blocks", {})
            slot = config["active"]
            blocked = blocks.pop(slot, None)
            self.plan_catalog()
            if blocked and self.registry["chatgpt"]["status"] != "verified":
                blocks[slot] = blocked
            return None
        require(action == "disconnect", "Usa Continue with ChatGPT para conectar.")
        self.registry.pop("chatgpt", None)
        self.db["enabled"] = [p for p in self.db["enabled"] if p != "chatgpt"]
        self.db["selected"].pop("chatgpt", None)
        self.clear_approvals("chatgpt")
        self.chatgpt.pending = self.chatgpt.retry = None
        if config.get("active"):
            config["cleanup"] = config.pop("active")
        if config.get("cleanup"):
            # Disable routing before revoking or clearing the saved session.
            self.save()
            try:
                revoked = self.chatgpt.disconnect(config["cleanup"])
            except providers.ERRORS as error:
                return providers.failure_status(error)
            config.pop("cleanup")
            if not revoked:
                return "revocation"
        return None

    def finish_chatgpt(self, query):
        with self.locked():
            config = self.db["chatgpt"]
            old = config.get("active")
            if config.get("cleanup"):
                return "storage"
            try:
                slot = self.chatgpt.finish(query, config)
            except providers.ERRORS as error:
                return providers.failure_status(error)
            if old != slot:
                self.clear_approvals("chatgpt")
                self.db.setdefault("selected", {}).pop("chatgpt", None)
            if "chatgpt" not in self.db["enabled"]:
                self.db["enabled"].append("chatgpt")
            self.db["revision"] += 1
            self.save()
            return "connected"

    def save(self):
        store.atomic(self.path, store.encode(self.db), replace=self.path.exists())

    def available_models(self):
        selected = self.db["selected"]
        choices = {}
        for provider in ("ollama", "chatgpt", *providers.KEYS):
            entry = self.registry.get(provider, {})
            if provider not in self.db["enabled"] or entry.get("status") != "verified":
                continue
            for model in entry["models"]:
                if provider not in selected or model["id"] in selected[provider]:
                    choices.setdefault((provider, model["id"]), model)
        return choices

    def favorite_choices(self):
        available = self.available_models()
        groups = {}
        for (provider, model), details in available.items():
            options = groups.setdefault(model_key(provider, model), [])
            options.append(dict(provider=provider, id=model, name=details.get("name", model), available=True))
        minimum = min(5, len(groups))
        saved = self.db.get("favorites", [])
        for provider, model in saved:
            if (provider, model) not in available:
                options = groups.setdefault(model_key(provider, model), [])
                options.append(dict(provider=provider, id=model, name=model, available=False))
        suggested = [[options[0]["provider"], options[0]["id"]] for options in list(groups.values())[:minimum]]
        return dict(saved=saved, suggested=[] if "favorites" in self.db else suggested,
                    minimum=minimum, groups=list(groups.values()))

    def save_favorites(self, choices):
        available = self.available_models()
        minimum = min(5, len({model_key(*pair) for pair in available}))
        require(type(choices) is list and minimum <= len(choices) <= 10 and
                all(type(pair) is list and len(pair) == 2 and all(isinstance(v, str) for v in pair) for pair in choices),
                f"Elige entre {minimum} y 10 modelos favoritos.")
        require(len({model_key(*pair) for pair in choices}) == len(choices), "Elige un proveedor por modelo favorito.")
        require(all(tuple(pair) in available or pair in self.db.get("favorites", []) for pair in choices),
                "Elige modelos habilitados y verificados.")
        self.db["favorites"] = choices

    @contextmanager
    def locked(self):
        # One process-independent critical section from fresh policy through reservation and delivery.
        with (self.library.home / "intelligence.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.db = dict(schema=1, scopes={}, enabled=[], usage={}, events=[], revision=0)
            if self.path.exists():
                store.owned(self.path)
                self.db = json.loads(self.path.read_bytes())
                require(self.db["schema"] == 1, "Configuración incompatible.")
            else:
                if self.allowed:
                    self.db["enabled"].append("ollama")
            if self.seen_revision != self.db["revision"]:
                self.registry.clear()
                self.keys.clear()
                self.pending.clear()
                self.seen_revision = self.db["revision"]
            self.day = datetime.now(timezone.utc).date().isoformat()
            if self.db["usage"].get("day") != self.day:
                self.db["usage"] = dict(day=self.day, attempts={})
            self.db.setdefault("chatgpt", {})
            yield

    def call(self, q, redirect=None):
        with self.locked():
            if q["action"] == "chatgptStart":
                require(q["revision"] == self.db["revision"], "Actualiza los ajustes.")
                config = self.db["chatgpt"]
                require(not config.get("cleanup"), "Termina de desconectar la sesión anterior.")
                try:
                    address = self.chatgpt.start(config, redirect, q.get("account"), q.get("retry") is True)
                except providers.ERRORS as error:
                    return dict(operation=providers.failure_status(error))
                self.save()
                return dict(authorize=address)
            product, initiative = q["at"]
            root, here = [store.digest(store.encode([product, name])) for name in ("product", initiative)]
            self.ids = sorted({root, here})
            selected = self.db.setdefault("selected", {})
            sources = self.db.setdefault("credentials", {})
            scopes = self.db["scopes"]
            default = defaults(any(p in self.db["enabled"] for p in ("ollama", "chatgpt")))
            parent = validate(scopes.get(root, default))
            current = validate(scopes.get(here, default))
            policy = effective(parent, current)
            if q["action"] == "cancelPreview":
                self.pending.pop(q["ticket"], None)
                return {}
            if q["action"] in ("route", "release"):
                return self.route(q, policy)
            operation = None
            if q["action"] != "info":
                require(q["revision"] == self.db["revision"], "Actualiza los ajustes.")
                self.pending.clear()
                self.db["revision"] += 1
                if q["action"] == "chatgptWelcome":
                    require("chatgpt" in self.db["enabled"], "Inicia sesión con ChatGPT primero.")
                    self.db["chatgpt"]["welcomed"] = True
                elif q["action"] == "preferences":
                    scopes[here] = current = validate(q["prefs"])
                    if root == here:
                        parent = current
                elif q["action"] == "favorites":
                    self.save_favorites(q["models"])
                else:
                    provider = q["provider"]
                    require(provider in PROVIDERS, "Proveedor desconocido.")
                    if q["action"] == "models":
                        choices = q["models"]
                        entry = self.registry.get(provider, {})
                        allowed = [m["id"] for m in entry["models"]] if entry.get("status") == "verified" else []
                        require(type(choices) is list and choices and all(m in allowed for m in choices),
                                "Elige al menos un modelo verificado.")
                        selected[provider] = list(dict.fromkeys(choices))
                    elif provider == "chatgpt":
                        operation = self.change_chatgpt(q["action"])
                    else:
                        require("credential" not in q or (q["action"] == "connect" and provider in providers.KEYS
                                and isinstance(q["credential"], str)), "Revisa la operación del proveedor.")
                        operation = self.change_provider(q, provider)
                parent, current = (validate(scopes.get(key, default)) for key in (root, here))
                policy = effective(parent, current)
                self.save()
                self.seen_revision = self.db["revision"]
            enabled = self.db["enabled"]
            origin = self.db.get("ollama_origin", self.origins[0])
            for provider in enabled:
                if provider not in self.registry:
                    if provider == "ollama" and origin not in self.origins:
                        self.registry[provider] = dict(status="instance", models=[])
                    elif provider == "chatgpt":
                        self.plan_catalog()
                    else:
                        self.publish(provider, *self.probe(provider, origin=origin if provider == "ollama" else None))
            if (q.get("detect") is True and "ollama" not in enabled and "ollama" not in self.registry
                    and self.db.get("ollama_detection", True)):
                entry, _ = self.probe("ollama", origin=self.origins[0])
                if entry["status"] == "verified":
                    entry["status"] = "detected"
                self.publish("ollama", entry, None)
            registry = {p: dict(self.registry.get(p, dict(status="none", models=[])), enabled=p in enabled,
                                cleanup=sources.get(p) == "deleting") for p in PROVIDERS}
            config = self.db["chatgpt"]
            accounts = []
            if q.get("detect") is True or q.get("provider") == "chatgpt":
                try:
                    accounts = self.chatgpt.accounts(config)
                except providers.ERRORS as error:
                    operation = providers.failure_status(error)
            registry["chatgpt"]["cleanup"] = bool(config.get("cleanup"))
            registry["chatgpt"]["welcome"] = "chatgpt" in enabled and not config.get("welcomed") and (
                registry["chatgpt"]["status"] in ("verified", "catalog"))
            return dict(providers=registry, selected=selected, prefs=current, parent=parent, effective=policy,
                        remaining=self.remaining(), revision=self.db["revision"], operation=operation,
                        favorites=self.favorite_choices(), ollama=dict(origin=origin, choices=self.origins),
                        chatgptAccounts=accounts)

    def remaining(self):
        attempts = self.db["usage"]["attempts"]
        return max(0, min(self.db["scopes"].get(k, defaults(False))["daily"] - attempts.get(k, 0)
                          for k in self.ids))

    def record(self, event):
        self.db["events"] = self.db["events"][-199:] + [dict(event, day=self.day)]
        self.save()

    def route(self, q, policy):
        mode = q["mode"]
        require(mode in MODES, "Elige un modo.")

        def read():
            return self.library.call(dict(action="ask", at=q["at"], version=q["version"]))

        context = read()
        text = context["text"]
        task = classification.rules(text)
        if task == "unknown" and any(re.search(r"(?<![\w-])" + re.escape(pin["id"]) + r"(?![\w-])",
                                               text, re.I) for pin in context["pins"]):
            task = "memory_retrieval"

        def respond(answer, meta, view=None):
            result = self.library.call(dict(action="answer", at=q["at"], version=q["version"],
                                            reply=answer, meta=meta))
            return dict(result, view=view)

        def builtin(answer, reason, view=None):
            return respond(answer, dict(provider="native", id=NATIVE, consumption="local", reason=reason, task=task), view)

        preview = None
        if q["action"] == "release":
            preview = self.pending.pop(q["ticket"], None)
            require(preview and preview["expires"] > time.monotonic()
                    and preview["at"] == q["at"] and preview["version"] == q["version"]
                    and preview["mode"] == mode and preview["text"] == text
                    and preview["revision"] == self.db["revision"], "Autorización caducada. Revisa el mensaje.")
        summary = turn_context.status(context)
        if summary:
            return builtin(summary, "Estado registrado en este contexto")
        answer, view = native(context, task)
        if answer and not (context["items"] and mode != "native" and task == "memory_retrieval"):
            return builtin(answer, "Consulta del contexto activo", view)
        if mode == "native":
            return dict(note=True)
        if task == "visual_analysis" and not context["items"]:
            return builtin("Describe la imagen o pega su texto. Esta conversación admite mensajes de texto.",
                           "Los archivos permanecen en el equipo")
        require(len(text) <= 6000, "Mensaje guardado. Para generar, usa hasta 6000 caracteres.")
        prompt, restricted, recipient = turn_context.build(context)
        if prompt is None:
            return builtin("Falta contexto o supera el límite. Usa Preparar contexto para elegir mensajes, fuentes o revisiones.",
                           "Contexto insuficiente")
        if turn_context.followup(text) and task == "unknown":
            task = "editorial_writing"
        account = self.db["chatgpt"].get("active")
        if recipient == "chatgpt" and (not account or context["previous"].get("route", {}).get("account") != account):
            restricted = True
        external = (not restricted and mode != "local" and policy["privacy"] != "local" and not classification.private(text)
                    and self.remaining() > 0)
        destinations = EXTERNAL if mode == "manual" else (policy["billing"],)
        models = [m for (p, _), m in self.available_models().items() if p == "ollama" or
                  external and p in destinations and recipient in (None, p) and p in policy["approved"]]
        local = next((m for m in models if m["provider"] == "ollama"), None)
        if restricted and mode == "manual" and q.get("manual", [None])[0] != "ollama":
            raise store.Refusal("La privacidad de este mensaje exige procesamiento local. Elige Solo local.")
        if task == "unknown" and mode != "manual":
            # A hint cannot create an external route, even at high confidence.
            models = [m for m in models if m["provider"] == "ollama"]
            if local and len(text.split()) >= 4:
                try:
                    hint, counts = classification.classify(local, text)
                    self.record(dict(provider="ollama", id=local["id"], task="classifier", **counts))
                    if hint["confidence"] >= .8 and not hint["needs_clarification"]:
                        task = hint["task_type"]
                except providers.ERRORS:
                    self.record(dict(provider="ollama", task="classifier", status="unavailable"))
            if task == "unknown" or task == "visual_analysis":
                return builtin("¿Qué quieres hacer con esta idea? Puedes pedir un resumen, una crítica o una traducción.",
                               "Necesito más contexto")
            answer, view = native(context, task)
            if answer:
                return builtin(answer, "Consulta local", view)
        favorites = {tuple(pair) for pair in self.db.get("favorites", [])}
        model, reason = choose(models, task, mode, q.get("manual"), favorites)
        if not model and restricted:
            return builtin("Este contexto se queda en el equipo. Verifica Ollama o prepara otro contexto.",
                           "Privacidad local")
        if not model:
            if mode == "local" or policy["privacy"] == "local" or policy["billing"] == "local":
                return builtin("Tu mensaje sigue en el equipo. Verifica Ollama en Ajustes → Inteligencia para usar un modelo local.",
                               "Sin modelo local disponible")
            if policy["billing"] == "chatgpt" and mode != "local":
                return builtin("Tu mensaje está guardado. Revisa el plan de ChatGPT y los permisos en Ajustes → Inteligencia.",
                               "Plan de ChatGPT sin ruta disponible")
            return builtin("Tu mensaje está guardado. Revisa proveedores, privacidad y límites en Ajustes → Inteligencia.",
                           "Sin modelo compatible autorizado")
        provider = model["provider"]
        effort = reasoning(model, task, mode)
        if mode == "manual" and q.get("effort"):
            require(q["effort"] in model["efforts"], "Intensidad incompatible.")
            effort = q["effort"]
        limit = min(policy["tokens"], model.get("output", 8192), 512 if mode == "economy" else 8192)
        meta = dict(provider=provider, id=model["id"], name=model.get("name", model["id"]),
                    consumption=CONSUMPTION[provider], effort=effort, reason=reason, task=task, limit=limit)
        if provider in providers.KEYS:
            meta["rates"] = model["rates"]
        if preview:
            require(preview["meta"] == meta, "Cambió el destino. Revisa el mensaje.")
        if provider != "ollama":
            require(external and provider in policy["approved"] and not restricted
                    and recipient in (None, provider) and self.remaining() > 0, "Envío externo bloqueado.")
            require(q.get("revision") == self.db["revision"], "Cambió la política. Revisa Ajustes.")
            if mode != "manual":
                require(q.get("billing", policy["billing"]) == policy["billing"],
                        "Cambió la vía de consumo. Revisa Ajustes.")
            if preview:
                require(preview["prompt"] == prompt and preview["binding"] == store.digest(store.encode(context)),
                        "Cambió el contexto.")
            if (provider == "chatgpt" or policy["privacy"] == "ask" or prompt != text or "[" in text) and not preview:
                ticket = secrets.token_urlsafe(24)
                self.pending = {ticket: dict(at=q["at"], version=q["version"], mode=mode, meta=meta,
                                             text=text, prompt=prompt, binding=store.digest(store.encode(context)),
                                             revision=self.db["revision"], expires=time.monotonic()+300)}
                return dict(preview=dict(ticket=ticket, text=prompt, **meta))
            attempts = self.db["usage"]["attempts"]
            for k in self.ids:
                attempts[k] = attempts.get(k, 0) + 1
            self.record(dict(meta, status="reserved"))
        # Check for another edit, hold or custody change since classification/preview.
        require(read() == context, "Cambió el contexto.")
        try:
            if provider == "chatgpt":
                answer, counts = chatgpt.generate(self.chatgpt.access(account), model["id"], prompt, limit)
            else:
                answer, counts = providers.generate(model, prompt, limit, effort, self.keys.get(provider))
        except providers.ERRORS as e:
            status = providers.failure_status(e)
            if status != "plan_output":
                self.registry[provider].update(status=status, models=[])
                self.keys.pop(provider, None)
            if provider == "chatgpt" and status in ("plan_limit", "plan_ineligible", "plan_policy"):
                self.db["chatgpt"].setdefault("blocks", {})[account] = status
            diagnostic = e.diagnostic if isinstance(e, chatgpt.PlanFailure) else {}
            self.record(dict(meta, status=status, **diagnostic))
            if provider == "chatgpt":
                messages = {
                    "plan_limit": "Límite del plan de ChatGPT alcanzado. Revisa Administrar uso en Ajustes → Inteligencia.",
                    "plan_output": "La respuesta superó el límite de recepción de ODGI. Revisa el consumo en ChatGPT.",
                    "plan_ineligible": "La cuenta o el workspace de ChatGPT no son elegibles para esta solicitud.",
                    "plan_policy": "El workspace de ChatGPT restringió la solicitud. Revisa el acceso con el administrador.",
                    "plan_capability": "ChatGPT no pudo completar esta solicitud con el modelo elegido. Revisa el catálogo en Ajustes → Inteligencia.",
                    "plan_response": "ODGI no pudo validar una respuesta completa de ChatGPT. El mensaje sigue disponible en la conversación.",
                }
                if status in messages:
                    raise store.Refusal("Mensaje guardado. " + messages[status]) from None
            raise store.Refusal("Mensaje guardado. Revisa el estado del proveedor en Ajustes → Inteligencia.") from None
        generated = self.registry[provider]["generated"]
        if model["id"] not in generated:
            generated.append(model["id"])
        meta.update(counts, shareable=provider != "ollama" and not restricted, usd=estimate(model, counts))
        if provider == "chatgpt":
            meta["account"] = account
        self.record(dict(meta, status="completed"))
        return respond(answer, meta)
