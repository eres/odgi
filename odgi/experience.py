"""Initiative links and read-only deployment evidence for the local Workspace."""
from datetime import datetime, timezone
from http.client import HTTPSConnection, HTTPException
import ipaddress
import json
import os
import re
import threading
from urllib.parse import quote, unquote, urlencode, urlsplit, urlunsplit

from .store import Refusal, digest, encode, owned, require

ROLES = ("preview", "production", "staging", "pull", "repository")
SHA = r"[a-f0-9]{40}"
REPO = r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+"
BRANCH = r"[^\s\x00-\x1f\\?#]{1,240}"
VERCEL_ID = r"(?:prj|team|dpl|env)_[A-Za-z0-9]+"
KEYS = {"github": "ODGI_EXPERIENCE_GITHUB_TOKEN", "vercel": "ODGI_EXPERIENCE_VERCEL_TOKEN"}
HOSTS = {"github": "api.github.com", "vercel": "api.vercel.com"}
MAX_HISTORY = 200


def valid_path(value):
    decoded = unquote(value)
    return (value.startswith("/") and not decoded.startswith("//")
            and not re.search(r"[\\?#\x00-\x1f\x7f-\x9f]", decoded)
            and not re.search(r"\s", value)
            and not any(part in (".", "..") for part in decoded.split("/"))
            and not re.search(r"%(?![\da-fA-F]{2})|%2f|%25", value, re.I))


def valid_url(value):
    require(isinstance(value, str) and 0 < len(value) <= 2048 and
            not re.search(r"[\s\\?#\x00-\x1f\x7f-\x9f]", value),
            "Usa una URL sin consultas, fragmentos ni credenciales.")
    url = urlsplit(value)
    host = url.hostname or ""
    local = host == "localhost" or host.endswith(".local")
    try:
        ip = ipaddress.ip_address(host)
        local |= ip.is_loopback or (any(ip in ipaddress.ip_network(net) for net in (
            "10.0.0.0/8", "100.64.0.0/10", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")))
    except ValueError:
        pass
    require((url.scheme == "https" or url.scheme == "http" and local)
            and re.fullmatch(r"[a-zA-Z0-9.\-:\[\]]+", url.netloc)
            and host and (url.port is None or 0 < url.port < 65536)
            and (not url.path or valid_path(url.path)), "Revisa la URL. Usa HTTPS o una dirección HTTP local.")
    return urlunsplit(url)


def normalize(raw, product):
    if product:
        base = raw.get("base", "").strip()
        return {"base": valid_url(base)} if base else {}
    path = raw.get("path", "").strip()
    require(len(path) <= 1024 and (not path or valid_path(path)), "Usa una ruta como /trabajo/caso.")
    links = {}
    for role in ROLES:
        item = raw.get("links", {}).get(role, {})
        url = item.get("url", "").strip()
        revision = item.get("revision", "").strip()
        require(len(revision) <= 160 and not re.search(r"[\x00-\x1f\x7f]", revision),
                "Revisa la referencia de revisión.")
        if url:
            links[role] = dict(url=valid_url(url), revision=revision, restricted=item.get("restricted") is True)
            access = item.get("access", "").strip()
            if access and links[role]["restricted"]:
                login = urlsplit(valid_url(access))
                destination = urlsplit(links[role]["url"])
                require((login.scheme, login.hostname, login.port) ==
                        (destination.scheme, destination.hostname, destination.port),
                        "La página de acceso debe pertenecer al mismo origen.")
                links[role]["access"] = access
    require(not links.get("preview") or not links.get("production")
            or links["preview"]["url"].rstrip("/") != links["production"]["url"].rstrip("/"),
            "Vista previa y producción requieren enlaces distintos.")
    return dict(path=path, links=links, inherit=raw.get("inherit") is not False)


def local(library, p, c, key, iid, q):
    config = c.get("experience", {})
    product = iid == "product"
    base = p["contexts"]["product"].get("experience", {}).get("base", "")
    version = digest(encode(config))
    if q["action"] == "experienceSettings":
        require(q.get("versionExperience") == version, "La configuración cambió. Vuelve a abrirla.")
        c["experience"] = config = normalize(q["settings"], product)
        version = digest(encode(config))
        if product:
            base = config.get("base", "")
    if product:
        return dict(settings=config, version=version)
    grant = connected_grant(c.get("serviceBindings", {}))
    file = library.home / "experience-grants.json"
    if "serviceBindings" not in c and (file.exists() or file.is_symlink()):
        try:
            owned(file)
            require(file.stat().st_size <= 262144, "Revisa el tamaño de las autorizaciones.")
            grant = json.loads(file.read_bytes()).get(key, {}).get(iid, {})
            validate_grant(grant)
        except (Refusal, ValueError, OSError, TypeError, KeyError, AttributeError):
            grant = {"invalid": True}
    binding = digest(encode([p["identity"], config, base, grant]))
    history = c.get("experienceHistory", [])
    if q["action"] == "experienceRecord":
        require(q["binding"] == binding, "El enlace cambió. Actualiza antes de registrarlo.")
        entry = q["entry"]
        if not any(all(h.get(k) == v for k, v in entry.items()) for h in history):
            require(len(history) < MAX_HISTORY, "El historial de esta iniciativa alcanzó su límite.")
            history = c["experienceHistory"] = history + [dict(entry, date=timestamp())]
    return dict(settings=config, version=version, base=base, grant=grant, binding=binding, history=history)


def connected_grant(binding):
    github = binding.get("github", {})
    vercel = binding.get("vercel", {})
    repo = github.get("name") or vercel.get("repo")
    if not repo:
        return {}
    grant = dict(repo=repo, connected=binding)
    if github:
        grant.update({k: github[k] for k in ("pull", "previewBranch", "stagingBranch", "productionBranch") if k in github})
        if github.get("private"):
            grant["restricted"] = ["repository", "pull"]
    if vercel and vercel.get("repo", "").lower() == repo.lower():
        grant.update(project=vercel["project"], team=vercel["team"])
        for key in ("previewBranch", "stagingBranch", "productionBranch"):
            if vercel.get(key):
                grant.setdefault(key, vercel[key])
        grant.setdefault("productionBranch", "main")
    return grant


def validate_grant(grant):
    if not grant:
        return
    if (not re.fullmatch(REPO, grant["repo"])
            or any(x in (".", "..") for x in grant["repo"].split("/"))
            or not isinstance(grant, dict)):
        raise ValueError
    for key in ("previewBranch", "stagingBranch", "productionBranch"):
        if key in grant and not re.fullmatch(BRANCH, grant[key]):
            raise ValueError
    if "pull" in grant and (type(grant["pull"]) is not int or not 0 < grant["pull"] < 10**10):
        raise ValueError
    identifiers = {"project": "prj_", "team": "team_", "stagingEnvironment": "env_"}
    for key, prefix in identifiers.items():
        if key in grant and (not re.fullmatch(VERCEL_ID, grant[key]) or not grant[key].startswith(prefix)):
            raise ValueError
    if "restricted" in grant and (not isinstance(grant["restricted"], list)
                                   or not all(x in ROLES for x in grant["restricted"])):
        raise ValueError


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Unavailable(Exception):
    pass


class ReadAPI:
    def __init__(self):
        self.tokens = {provider: os.environ.pop(key, "") for provider, key in KEYS.items()}

    def __call__(self, provider, path, **params):
        token = self.tokens[provider]
        if provider == "vercel" and not token:
            raise Unavailable("unverified")
        headers = {"User-Agent": "ODGI-workspace", "Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if provider == "github":
            headers["X-GitHub-Api-Version"] = "2022-11-28"
        connection = HTTPSConnection(HOSTS[provider], timeout=3)
        try:
            connection.request("GET", path + ("?" + urlencode(params) if params else ""), headers=headers)
            response = connection.getresponse()
            if response.status in (401, 403) and response.getheader("X-RateLimit-Remaining") != "0":
                raise Unavailable("restricted")
            if response.status == 404:
                raise Unavailable("notFound")
            if response.status != 200:
                raise Unavailable("unverified")
            body = response.read(2097153)
            if len(body) > 2097152:
                raise Unavailable("unverified")
            return json.loads(body)
        except (OSError, HTTPException, ValueError) as exc:
            raise Unavailable("unverified") from exc
        finally:
            connection.close()


def sha(value):
    return value if isinstance(value, str) and re.fullmatch(SHA, value) else ""


def git_read(read, grant):
    repo = grant["repo"]
    endpoint = "/repos/" + repo
    branch = grant.get("previewBranch", "")
    observation = dict(branch=branch, change="", merge="", state="unverified")
    try:
        if grant.get("pull"):
            pull = read("github", endpoint + "/pulls/" + str(grant["pull"]))
            head = pull["head"]
            if (head.get("repo") or {}).get("full_name", "").lower() != repo.lower() or (
                    branch and branch != head["ref"]):
                return dict(observation, state="mismatch")
            observation.update(branch=head["ref"], change=sha(head["sha"]), state="ready")
            if pull.get("merged") is True and pull["base"]["ref"] == grant.get("productionBranch", "main"):
                observation["merge"] = sha(pull.get("merge_commit_sha"))
        elif branch:
            commit = read("github", endpoint + "/commits/" + quote(branch, safe=""))
            observation.update(change=sha(commit["sha"]), state="ready")
    except Unavailable as exc:
        observation["state"] = str(exc)
    return observation


def deployment(row, grant, project, role, route, branch):
    project_id = row.get("projectId", project["id"])
    meta = row.get("meta") or {}
    source = row.get("gitSource") or {}
    project_repo = project.get("link") or {}
    owner_repo = (meta.get("githubOrg") or "") + "/" + (meta.get("githubRepo") or "")
    source_matches = (source.get("type") == "github" and source.get("repoId") is not None
                      and str(source["repoId"]) == str(project_repo.get("repoId")))
    revision = sha(source.get("sha") or meta.get("githubCommitSha"))
    ref = source.get("ref") or meta.get("githubCommitRef")
    custom = row.get("customEnvironment")
    env = row.get("customEnvironmentId") or (custom.get("id") if isinstance(custom, dict) else custom)
    target = row.get("target")
    matches_env = {
        "preview": not env and target in (None, "preview"),
        "staging": (env == grant["stagingEnvironment"] if grant.get("stagingEnvironment")
                    else not env and target in (None, "preview", "staging")),
        "production": target == "production" and not env,
    }
    if (project_id != grant["project"] or not matches_env[role] or not revision or ref != branch
            or not (owner_repo.lower() == grant["repo"].lower() or source_matches)
            or (owner_repo != "/" and owner_repo.lower() != grant["repo"].lower())
            or (source.get("sha") and meta.get("githubCommitSha") and source["sha"] != meta["githubCommitSha"])
            or (source.get("ref") and meta.get("githubCommitRef") and source["ref"] != meta["githubCommitRef"])):
        return None
    raw_state = row.get("readyState") or row.get("state")
    host = row.get("url") or ""
    state = {"READY": "ready", "ERROR": "failed", "CANCELED": "failed", "BLOCKED": "restricted",
             "QUEUED": "pending", "BUILDING": "pending", "INITIALIZING": "pending",
             "DEPLOYING": "pending"}.get(raw_state, "unverified")
    result = dict(revision=revision, state=state)
    if state == "ready":
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.vercel\.app", host):
            return dict(result, state="unverified")
        result.update(url="https://" + host + route, source="vercel",
                      restricted=bool(role in grant.get("restricted", []) or any(project.get(k) for k in
                                      ("ssoProtection", "passwordProtection", "trustedIps"))),
                      deployment=row.get("uid") or row.get("id") or "")
    return result


def branch_overlay(read, params, grant, project, role, route, branch, wanted, unknown):
    if not branch:
        return {}
    try:
        rows = []
        query = dict(params, projectId=grant["project"], limit=30)
        query["meta-githubCommitRef"] = branch
        for _ in range(3):
            page = read("vercel", "/v6/deployments", **query)
            rows.extend(page["deployments"])
            cursor = (page.get("pagination") or {}).get("next")
            if not cursor:
                break
            query["until"] = cursor
        matches = [d for row in sorted(rows, key=lambda d: d.get("created") or d.get("createdAt") or 0, reverse=True)
                   if (d := deployment(row, grant, project, role, route, branch))]
        ready = next((d for d in matches if d["state"] == "ready"), None)
        latest = next((d for d in matches if d["revision"] == wanted), None)
        state = (latest["state"] if latest else "unverified") if wanted else (
            unknown or (matches[0]["state"] if matches else "missing"))
        return dict(link=ready, state=state, change=wanted or (matches[0]["revision"] if matches else ""))
    except Unavailable as exc:
        return dict(state=str(exc))


def resolve(read, grant, route, production_enabled=True):
    if not grant or not route:
        return {}
    if grant.get("invalid"):
        return {"preview": {"state": "unverified"}}
    github = git_read(read, grant)
    repo = grant["repo"]
    forced = set(grant.get("restricted", []))
    result = {"repository": {"link": dict(url="https://github.com/" + repo, source="github",
                                          restricted="repository" in forced)}}
    if grant.get("pull"):
        result["pull"] = {"link": dict(url="https://github.com/" + repo + "/pull/" + str(grant["pull"]),
                                      source="github", restricted=("pull" in forced
                                                                    or github["state"] == "restricted"))}
    if not grant.get("project"):
        result["preview"] = dict(state="unverified")
        return result
    params = {"teamId": grant["team"]} if grant.get("team") else {}
    try:
        project = read("vercel", "/v9/projects/" + grant["project"], **params)
        link = project.get("link") or {}
        if (project.get("id") != grant["project"] or link.get("type") != "github"
                or ((link.get("org") or "") + "/" + (link.get("repo") or "")).lower() != repo.lower()
                or (grant.get("team") and project.get("accountId") != grant["team"])):
            raise Unavailable("unverified")
    except Unavailable as exc:
        result.update({role: dict(state=str(exc)) for role in ("preview", "production", "staging")
                       if role != "staging" or grant.get("stagingBranch")})
        return result
    plan = (("preview", github["branch"], github["change"], None if github["change"] else github["state"]),
            ("staging", grant.get("stagingBranch"), "", None))
    for role, branch, wanted, unknown in plan:
        if role == "preview" and github["state"] == "mismatch":
            result[role] = dict(state="mismatch")
        elif branch:
            result[role] = branch_overlay(read, params, grant, project, role, route, branch, wanted, unknown)
        elif role == "preview":
            result[role] = dict(state=github["state"] if grant.get("pull") else "missing")
    if not production_enabled:
        return result
    branch = grant.get("productionBranch", link.get("productionBranch") or "main")
    live = ((project.get("targets") or {}).get("production") or {}).get("id")
    production = result["production"] = dict(state="unverified", change=github["merge"])
    if not isinstance(live, str) or not re.fullmatch(r"dpl_[A-Za-z0-9]+", live):
        if github["merge"]:
            attempt = branch_overlay(read, params, grant, project, "production", route, branch, github["merge"], None)
            production["state"] = attempt["state"] if attempt["state"] in ("pending", "failed", "restricted") else "undeployed"
        return result
    try:
        row = read("vercel", "/v13/deployments/" + live, withGitRepoInfo="true", **params)
        release = deployment(row, grant, project, "production", route, branch)
        if (release and release.get("deployment") == live and release["state"] == "ready"
                and row.get("readySubstate") in (None, "PROMOTED") and not row.get("aliasError")):
            production["link"] = release
            if github["merge"]:
                merged = github["merge"]
                deployed = release["revision"]
                comparison = "identical" if deployed == merged else read(
                    "github", "/repos/" + repo + "/compare/" + merged + "..." + deployed)["status"]
                production["state"] = "ready" if comparison in ("ahead", "identical") else "undeployed"
            else:
                production["state"] = "current"
            # Track newer jobs separately. An older deployment can still serve production.
            if production["state"] == "undeployed":
                attempt = branch_overlay(read, params, grant, project, "production", route, branch, github["merge"], None)
                if attempt.get("state") in ("pending", "failed", "restricted"):
                    production["state"] = attempt["state"]
    except Unavailable as exc:
        production["state"] = str(exc)
    return result


def joined(base, path):
    url = urlsplit(base)
    return urlunsplit(url._replace(path=url.path.rstrip("/") + path))


class Experience:
    def __init__(self, library, read=None, services=None):
        self.library = library
        self.read = read if read is not None else ReadAPI()
        self.services = services
        self.observations = {}
        self.lock = threading.Lock()

    def call(self, q):
        op = q["action"]
        at = q.get("at")
        require(type(at) is list and len(at) == 2 and all(isinstance(i, str) for i in at), "Revisa la iniciativa.")
        if op == "experienceRecord":
            return self.record(q)
        snapshot = self.library.call(q)
        if at[1] == "product" or op == "experienceSettings" or q.get("settingsOnly") is True:
            return {k: snapshot[k] for k in ("settings", "version")}
        state = self.view(snapshot)
        # The grants/settings may have been revoked while the network read was in flight.
        require(snapshot["binding"] == self.library.call(dict(action="experience", at=at))["binding"],
                "El alcance cambió. Actualiza la experiencia.")
        with self.lock:
            self.observations[tuple(at)] = (snapshot["binding"], state.pop("entries"))
        return state

    def view(self, snapshot):
        config, base, grant = (snapshot[k] for k in ("settings", "base", "grant"))
        path, manual = config.get("path", ""), config.get("links", {})
        failures = {}
        read = self.read
        if self.services and grant.get("connected"):
            read, failures = self.services.reader(grant["connected"])
        try:
            remote = resolve(read, grant, path, config.get("inherit", True))
        except (KeyError, TypeError, AttributeError, ValueError):
            remote = {"preview": dict(state="unverified"), "production": dict(state="unverified")}
        if grant and not path:
            remote["preview"] = dict(state="route")
            if not grant.get("invalid"):
                remote["repository"] = {"link": dict(url="https://github.com/" + grant["repo"], source="github",
                                                     restricted="repository" in grant.get("restricted", []))}
                if grant.get("pull"):
                    remote["pull"] = {"link": dict(url=remote["repository"]["link"]["url"] + "/pull/"
                                                  + str(grant["pull"]), source="github",
                                                  restricted="pull" in grant.get("restricted", []))}
        if failures.get("github") == "restricted" or failures.get("vercel") == "restricted" and not (
                grant.get("connected") or {}).get("github"):
            for key in ("repository", "pull"):
                remote.pop(key, None)
        if grant.get("connected") and not path and failures:
            remote["preview"] = dict(state=next(iter(failures.values())))
        rows = {k: remote.get(k, {}).copy() for k in ROLES}
        if not config.get("inherit", True):
            rows["production"] = {}
        for role, item in manual.items():
            row = rows[role]
            if row.get("link") and row["link"]["url"] != item["url"]:
                row["observed"] = row["link"]
            row.update(link=dict(item, source="manual"))
        production = rows["production"]
        if base and path and config.get("inherit", True) and "production" not in manual:
            url = joined(base, path)
            if production.get("link") and production["link"]["url"] != url:
                production["observed"] = production["link"]
            if not production.get("link") or production["link"]["url"] != url:
                production["link"] = dict(url=url, source="product")
        preview = rows["preview"]
        if preview.get("link") and production.get("link") and (
                preview["link"]["url"].rstrip("/") == production["link"]["url"].rstrip("/")):
            preview.update(link=None, state="same")
        if not preview:
            preview["state"] = "missing"
        grant_version = digest(encode(grant))
        history = [h for h in snapshot["history"] if h.get("source") != "vercel"
                   or (grant_version == h.get("grant") and failures.get("vercel") != "restricted")]
        entries = {}
        for role, row in rows.items():
            if role not in ("preview", "production", "staging"):
                continue
            for key, record_key in (("link", "record"), ("observed", "observedRecord")):
                link = row.get(key)
                if not link:
                    continue
                entry = dict(role=role, url=link["url"], source=link["source"],
                             revision=link.get("revision", ""), restricted=link.get("restricted", False))
                if link["source"] == "vercel":
                    entry.update(grant=grant_version, deployment=link["deployment"])
                token = digest(encode(entry))
                entries[token] = entry
                row[record_key] = token
        return dict(settings=config, version=snapshot["version"], rows=rows, history=history,
                    checked=timestamp() if grant else "", entries=entries)

    def record(self, q):
        with self.lock:
            observation = self.observations.get(tuple(q["at"]))
        require(observation and q.get("record") in observation[1], "Actualiza el enlace antes de registrarlo.")
        binding, entries = observation
        entry = entries[q["record"]].copy()
        if self.services and entry["source"] == "vercel":
            snapshot = self.library.call(dict(action="experience", at=q["at"]))
            connected = snapshot["grant"].get("connected")
            if connected:
                _, failures = self.services.reader(connected)
                require("vercel" not in failures, "Verifica el acceso de Vercel antes de registrar la revisión.")
        if not entry["revision"]:
            value = q.get("revision", "").strip()
            require(len(value) <= 160 and bool(value) and not re.search(r"[\x00-\x1f\x7f]", value),
                    "Indica la revisión que evaluaste.")
            entry["revision"] = value
        self.library.call(dict(q, entry=entry, binding=binding))
        return {"recorded": True}
