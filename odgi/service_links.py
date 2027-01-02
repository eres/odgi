"""Opt-in provider connection and resource selection for Workspace Experience."""
from base64 import b64encode, urlsafe_b64encode
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import json
import re
import secrets
import threading
import time
from urllib.parse import quote, urlencode

from . import credentials, experience
from .store import digest, encode, require

SETTINGS = {
    "github": "https://github.com/settings/installations",
    "vercel": "https://vercel.com/dashboard/integrations",
}
CALLBACKS = {"/services/github/registered": ("github", "register"),
             "/services/github/callback": ("github", "authorize"),
             "/services/vercel/callback": ("vercel", "authorize")}
GH_PERMISSIONS = {"contents": "read", "pull_requests": "read", "metadata": "read"}
VERCEL_SCOPES = {"read:deployment", "read:project", "read:integration-configuration"}
PENDING_SECONDS = 600
MAX_BODY = 2_097_152


class ConnectionProblem(Exception):
    pass


def api_request(host, path, *, method="GET", token=None, basic=None, fields=None, body=None, **query):
    headers = {"Accept": "application/json", "User-Agent": "ODGI Workspace Experience"}
    if host == "api.github.com":
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    if token:
        headers["Authorization"] = "Bearer " + token
    if basic:
        headers["Authorization"] = "Basic " + b64encode(":".join(basic).encode("ascii")).decode("ascii")
    if fields is not None:
        body = urlencode(fields).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        body = encode(body)
        headers["Content-Type"] = "application/json"
    conn = HTTPSConnection(host, timeout=6)
    try:
        conn.request(method, path + ("?" + urlencode(query) if query else ""), body=body, headers=headers)
        response = conn.getresponse()
        if response.status == 204:
            return {}
        if response.status in (401, 403, 404):
            raise ConnectionProblem("restricted")
        if not 200 <= response.status < 300:
            raise ConnectionProblem("unavailable")
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ConnectionProblem("unavailable")
        reply = json.loads(raw)
        if isinstance(reply, dict) and reply.get("error"):
            raise ConnectionProblem("restricted")
        return reply
    except (OSError, HTTPException, ValueError, TypeError):
        raise ConnectionProblem("unavailable") from None
    finally:
        conn.close()


def field(value, regex):
    if not isinstance(value, str) or not re.fullmatch(regex, value):
        raise ConnectionProblem("unverified")
    return value


def numeric(value):
    if type(value) is not int or value <= 0:
        raise ConnectionProblem("unverified")
    return value


def github_permissions(permissions):
    return (isinstance(permissions, dict) and permissions.get("contents") == "read"
            and permissions.get("pull_requests") == "read"
            and all(GH_PERMISSIONS.get(k) == v for k, v in permissions.items()))


def vercel_permissions(configuration):
    scopes = configuration.get("scopes", [])
    return (isinstance(scopes, list) and all(isinstance(s, str) for s in scopes)
            and set(scopes) == VERCEL_SCOPES
            and isinstance(configuration.get("projects"), list) and not configuration.get("disabledAt"))


class Connections:
    def __init__(self, library, host, request=None, vault=None):
        self.library = library
        self.origin = "http://" + host
        self.request = request if request is not None else api_request
        self.vault = vault if vault is not None else credentials.Vault("experience-" + digest(str(library.home).encode()))
        self.lock = threading.RLock()
        self.pending = {}
        self.vercel_cache = None
        self.outcome = {}

    def read(self, provider):
        value = self.vault.access(provider)
        return json.loads(value) if value else {}

    def persist(self, provider, record):
        self.vault.access(provider, "set", json.dumps(record, ensure_ascii=True))

    def redirect(self, provider, flow="authorize"):
        return self.origin + next(path for path, value in CALLBACKS.items() if value == (provider, flow))

    def status(self, provider):
        try:
            record = self.read(provider)
        except credentials.Unavailable:
            return dict(state="vault", manage=SETTINGS[provider])
        pending = self.pending.get(provider)
        state = ("waiting" if pending and pending["expires"] > time.monotonic() else
                 self.outcome.get(provider) or
                 ("connected" if record.get("account") else "registered" if record else "disconnected"))
        result = dict(state=state, manage=SETTINGS[provider], callback=self.redirect(provider))
        if record.get("slug") and provider == "github":
            result["install"] = f'https://github.com/apps/{record["slug"]}/installations/new'
        if record.get("account"):
            result["account"] = record["account"]
        return result

    def start(self, provider, q):
        record = self.read(provider)
        if provider == "vercel" and ("client" in q or not record):
            if q.get("confirmed") is not True:
                raise ConnectionProblem("permissions")
            record = dict(client=field(q.get("client"), r"oac_[A-Za-z0-9]{8,100}"),
                          secret=field(q.get("secret"), r"[!-~]{10,256}"),
                          slug=field(q.get("slug"), r"[a-z0-9-]{2,64}"))
        flow = "register" if provider == "github" and not record else "authorize"
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48)
        self.pending[provider] = dict(state=state, verifier=verifier, flow=flow, record=record,
                                      expires=time.monotonic() + PENDING_SECONDS)
        self.outcome.pop(provider, None)
        if flow == "register":
            return dict(url="/services/github/setup?" + urlencode(dict(state=state)))
        if provider == "github":
            challenge = urlsafe_b64encode(sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
            params = dict(client_id=record["client"], redirect_uri=self.redirect(provider),
                          state=state, code_challenge=challenge, code_challenge_method="S256")
            return dict(url="https://github.com/login/oauth/authorize?" + urlencode(params))
        return dict(url=f'https://vercel.com/integrations/{record["slug"]}/new?' + urlencode(dict(state=state)))

    def pending_state(self, provider, flow, state):
        pending = self.pending.get(provider, {})
        if (pending.get("flow") != flow or pending["expires"] <= time.monotonic() or not isinstance(state, str)
                or not state.isascii() or not secrets.compare_digest(pending["state"], state)):
            raise ConnectionProblem("state")
        return pending

    def manifest(self, state):
        with self.lock:
            self.pending_state("github", "register", state)
            return dict(name="ODGI Experience " + sha256(state.encode()).hexdigest()[:8], url="https://github.com/eres/odgi",
                        public=False, hook_attributes=dict(active=False), default_permissions=GH_PERMISSIONS,
                        redirect_url=self.redirect("github", "register"),
                        callback_urls=[self.redirect("github")])

    def finish(self, provider, flow, params):
        with self.lock:
            pending = self.pending_state(provider, flow, params.get("state"))
            self.pending.pop(provider)
            try:
                if params.get("error"):
                    raise ConnectionProblem("canceled")
                code = field(params.get("code"), r"[A-Za-z0-9_.-]{6,512}")
                if flow == "register":
                    reply = self.request("api.github.com", f"/app-manifests/{code}/conversions", method="POST")
                    if not github_permissions(reply.get("permissions")):
                        raise ConnectionProblem("permissions")
                    record = dict(id=numeric(reply.get("id")), client=field(reply.get("client_id"), r"[A-Za-z0-9.]{6,128}"),
                                  secret=field(reply.get("client_secret"), r"[!-~]{10,256}"),
                                  slug=field(reply.get("slug"), r"[a-z0-9-]{2,100}"))
                    self.persist(provider, record)
                    return "registered"
                record = pending["record"].copy()
                auth = dict(client_id=record["client"], client_secret=record["secret"])
                if provider == "github":
                    reply = self.request("github.com", "/login/oauth/access_token", method="POST", fields=dict(
                        auth, code=code, redirect_uri=self.redirect(provider), code_verifier=pending["verifier"]))
                    self.github_session(record, reply)
                    account = self.get(provider, record["token"], "/user")
                    record.update(actor=numeric(account.get("id")),
                                  account=field(account.get("login"), r"[A-Za-z0-9-]{1,100}"))
                    self.github_resources(record)
                else:
                    reply = self.request("api.vercel.com", "/v2/oauth/access_token", method="POST", fields=dict(
                        auth, code=code, redirect_uri=self.redirect(provider)))
                    installation = field(reply.get("installation_id"), r"icfg_[A-Za-z0-9]+")
                    team = reply.get("team_id") or ""
                    if team:
                        field(team, r"team_[A-Za-z0-9]+")
                    record.update(installation=installation, team=team)
                    configuration, _ = self.vercel_configuration(record, force=True)
                    record["account"] = team or field(reply.get("user_id"), r"[A-Za-z0-9_-]{1,128}")
                    if configuration.get("slug"):
                        record["account"] = field(configuration["slug"], r"[A-Za-z0-9_-]{1,128}")
                self.persist(provider, record)
                return "connected"
            except ConnectionProblem as exc:
                self.outcome[provider] = str(exc)
                return str(exc)
            except credentials.Unavailable:
                self.outcome[provider] = "vault"
                return "vault"

    def github_session(self, record, response):
        if response.get("scope", ""):
            raise ConnectionProblem("permissions")
        lifetime = response.get("expires_in")
        if type(lifetime) is not int or not 60 <= lifetime <= 30_000:
            raise ConnectionProblem("unverified")
        record.update(token=field(response.get("access_token"), r"ghu_[A-Za-z0-9_]{10,200}"),
                      refresh=field(response.get("refresh_token"), r"ghr_[A-Za-z0-9_]{10,200}"),
                      expires=int(time.time()) + lifetime)

    def github_token(self, record):
        if record["expires"] - time.time() < 60:
            reply = self.request("github.com", "/login/oauth/access_token", method="POST", fields=dict(
                client_id=record["client"], client_secret=record["secret"], grant_type="refresh_token",
                refresh_token=record["refresh"]))
            self.github_session(record, reply)
            self.persist("github", record)
        return record["token"]

    def get(self, provider, token, path, **params):
        return self.request(experience.HOSTS[provider], path, token=token, **params)

    def paged(self, provider, token, path, key=None, **params):
        for page in range(1, 6):
            reply = self.get(provider, token, path, page=page, per_page=100, **params)
            items = reply[key] if key else reply
            yield from items
            if len(items) < 100:
                break

    def github_resources(self, record, target=None):
        token = self.github_token(record)
        resources = {}
        for installation in self.paged("github", token, "/user/installations", "installations"):
            if installation.get("app_id") != record["id"] or installation.get("suspended_at"):
                continue
            if not github_permissions(installation.get("permissions")):
                raise ConnectionProblem("permissions")
            ident = numeric(installation.get("id"))
            if target and target["install"] != ident:
                continue
            for row in self.paged("github", token, f"/user/installations/{ident}/repositories", "repositories"):
                name = field(row.get("full_name"), experience.REPO)
                rid = numeric(row.get("id"))
                if not target or target["repository"] == rid and target["name"].lower() == name.lower():
                    resources[str(rid)] = dict(id=str(rid), name=name, install=ident, repository=rid,
                                                private=bool(row.get("private")))
        return resources, token

    def vercel_configuration(self, record, force=False):
        key = (record["client"], record["installation"])
        if not self.vercel_cache or self.vercel_cache[0] != key or self.vercel_cache[2] - time.monotonic() < 60 or force:
            reply = self.request("api.vercel.com", "/v2/oauth/access_token", method="POST", fields=dict(
                client_id=record["client"], client_secret=record["secret"], grant_type="client_credentials",
                installation_id=record["installation"]))
            if (reply.get("installation_id") != record["installation"]
                    or not isinstance(reply.get("scope"), str) or set(reply["scope"].split()) != VERCEL_SCOPES):
                raise ConnectionProblem("permissions")
            token = field(reply.get("access_token"), r"[!-~]{10,1024}")
            expiry = reply.get("expires_in")
            if type(expiry) is not int or not 60 <= expiry <= 3600:
                raise ConnectionProblem("unverified")
            self.vercel_cache = (key, token, time.monotonic() + expiry)
        token = self.vercel_cache[1]
        team = {"teamId": record["team"]} if record["team"] else {}
        config = self.get("vercel", token, "/v1/integrations/configuration/" + record["installation"], **team)
        if config.get("id") != record["installation"] or not vercel_permissions(config):
            self.vercel_cache = None
            raise ConnectionProblem("permissions")
        if record["team"] and (config.get("teamId") or config.get("ownerId")) != record["team"]:
            raise ConnectionProblem("restricted")
        return config, token

    def vercel_resources(self, record):
        config, token = self.vercel_configuration(record)
        team = {"teamId": record["team"]} if record["team"] else {}
        resources = {}
        authorized = list(dict.fromkeys(field(p, r"prj_[A-Za-z0-9]+") for p in config["projects"][:500]))
        resources = {}
        for offset in range(0, len(authorized), 30):
            batch = authorized[offset:offset + 30]
            page = self.get("vercel", token, "/v10/projects", ids=",".join(batch), limit=len(batch), **team)
            for data in page["projects"]:
                ident = data.get("id")
                if ident not in batch:
                    continue
                git = data.get("link") or {}
                repo = f'{git.get("org", "")}/{git.get("repo", "")}' if git.get("type") == "github" else ""
                resources[ident] = dict(id=ident, name=field(data.get("name"), r"[a-z0-9_.-]{1,100}"),
                                         team=record["team"], project=ident,
                                         repo=repo if re.fullmatch(experience.REPO, repo) else "",
                                         productionBranch=git.get("productionBranch", "main"))
        return resources, token

    def revoke(self, provider):
        record = self.read(provider)
        self.pending.pop(provider, None)
        self.outcome.pop(provider, None)
        if provider == "vercel":
            self.vercel_cache = None
            self.vault.access(provider, "remove")
            return dict(self.status(provider), state="revokedLocal")
        token = record.pop("token", None)
        external = True
        if token:
            try:
                self.request("api.github.com", "/applications/" + record["client"] + "/token", method="DELETE",
                             basic=(record["client"], record["secret"]), body=dict(access_token=token))
            except ConnectionProblem:
                external = False
        for key in ("account", "actor", "refresh", "expires"):
            record.pop(key, None)
        if record:
            self.persist(provider, record)
        return self.status(provider) if external else dict(self.status(provider), state="revokedLocal")

    def vercel_attempts(self, item, token):
        params = {"teamId": item["team"]} if item["team"] else {}
        page = self.get("vercel", token, "/v6/deployments", projectId=item["project"], limit=30, **params)
        branches = set()
        for row in page["deployments"]:
            meta = row.get("meta") or {}
            origin = (meta.get("githubOrg") or "") + "/" + (meta.get("githubRepo") or "")
            branch = meta.get("githubCommitRef", "")
            if (row.get("projectId", item["project"]) == item["project"] and origin.lower() == item["repo"].lower()
                    and re.fullmatch(experience.BRANCH, branch)):
                branches.add(branch)
        return sorted(branches)

    def discover(self, repo, token):
        endpoint = "/repos/" + repo
        branches = [field(x["name"], experience.BRANCH) for x in self.paged("github", token, endpoint + "/branches")]
        pulls = []
        for x in self.paged("github", token, endpoint + "/pulls", state="all"):
            head = x["head"]
            if (head.get("repo") or {}).get("full_name", "").lower() == repo.lower():
                pulls.append(dict(id=numeric(x["number"]), branch=field(head["ref"], experience.BRANCH),
                                  title=str(x.get("title", ""))[:120]))
        return dict(branches=branches, pulls=pulls)

    def call(self, q):
        name, op = q.get("provider"), q["action"]
        try:
            scope = self.library.call(dict(action="serviceScope", at=q["at"]))
            with self.lock:
                if op == "services":
                    return dict(providers={key: self.status(key) for key in SETTINGS},
                                **scope)
                require(name in SETTINGS, "Elige GitHub o Vercel.")
                if op == "serviceStart":
                    return self.start(name, q)
                if op == "serviceRevoke":
                    return self.revoke(name)
                if op == "serviceUnbind":
                    return self.library.call(dict(action="serviceBind", at=q["at"], provider=name, item=None,
                                                  serviceVersion=q.get("serviceVersion")))
                record = self.read(name)
                if not record.get("account"):
                    raise ConnectionProblem("disconnected")
                resources, token = (self.github_resources(record) if name == "github" else self.vercel_resources(record))
                self.outcome.pop(name, None)
                if op == "serviceList":
                    return dict(state="verified", items=[dict(id=x["id"], name=x["name"]) for x in resources.values()])
                item = resources.get(q.get("resource"))
                if not item:
                    raise ConnectionProblem("restricted")
                if op == "serviceDiscover":
                    return (self.discover(item["name"], token) if name == "github"
                            else dict(branches=self.vercel_attempts(item, token), pulls=[]))
                if op == "serviceBind":
                    if name == "github" and q["at"][1] != "product":
                        choices = self.discover(item["name"], token)
                        for name_of_branch in ("previewBranch", "stagingBranch", "productionBranch"):
                            value = q.get(name_of_branch, "")
                            if value:
                                require(value in choices["branches"], "Elige una rama verificada de este repositorio.")
                                item[name_of_branch] = value
                        pull = q.get("pull")
                        if pull is not None:
                            picked = next((x for x in choices["pulls"] if x["id"] == pull), None)
                            require(picked and item.get("previewBranch", picked["branch"]) == picked["branch"],
                                    "Elige un PR de la rama seleccionada.")
                            item.update(pull=pull, previewBranch=picked["branch"])
                    item["identity"] = record["actor"] if name == "github" else record["installation"]
                    if name == "vercel":
                        branches = self.vercel_attempts(item, token)
                        if q["at"][1] != "product":
                            for key in ("previewBranch", "stagingBranch", "productionBranch"):
                                if q.get(key):
                                    require(q[key] in branches, "Elige una rama observada en este proyecto.")
                                    item[key] = q[key]
                    return self.library.call(dict(action="serviceBind", at=q["at"], provider=name, item=item,
                                                  serviceVersion=q.get("serviceVersion")))
                raise ConnectionProblem("unavailable")
        except ConnectionProblem as exc:
            if name in SETTINGS and str(exc) not in ("disconnected", "state"):
                with self.lock:
                    self.outcome[name] = str(exc)
            return dict(state=str(exc))
        except credentials.Unavailable:
            return dict(state="vault")

    def reader(self, binding):
        # Resolve only this initiative's binding. Never fall back to an account
        # token after loss of the selected installation.
        tokens = {}
        failures = {}
        with self.lock:
            for name in SETTINGS:
                selected = binding.get(name)
                if not selected:
                    continue
                try:
                    record = self.read(name)
                    identity = record.get("actor") if name == "github" else record.get("installation")
                    if not record.get("account") or identity != selected["identity"]:
                        raise ConnectionProblem("restricted")
                    if name == "github":
                        repos, token = self.github_resources(record, selected)
                        if selected["id"] not in repos:
                            raise ConnectionProblem("restricted")
                    else:
                        configuration, token = self.vercel_configuration(record)
                        if selected["project"] not in configuration["projects"]:
                            raise ConnectionProblem("restricted")
                    tokens[name] = token
                except ConnectionProblem as exc:
                    failures[name] = "restricted" if str(exc) in ("restricted", "permissions") else "unverified"
                except (credentials.Unavailable, KeyError, TypeError, ValueError):
                    failures[name] = "unverified"

        def read(provider, path, **params):
            if provider not in tokens:
                raise experience.Unavailable(failures.get(provider, "unverified"))
            try:
                return self.get(provider, tokens[provider], path, **params)
            except ConnectionProblem as exc:
                raise experience.Unavailable("restricted" if str(exc) == "restricted" else "unverified") from None

        return read, failures
