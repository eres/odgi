"""Disposable private retrieval over an explicit set of sources. No model or network."""
from collections import defaultdict
from datetime import date
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
from types import SimpleNamespace
import unicodedata

from . import dgf, foundation, project
from .store import digest, encode, locked, owned, require


def words(text):
    normalized = unicodedata.normalize("NFD", text.casefold())
    plain = "".join(c for c in normalized if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+", plain)


def searchable(row):
    # Avoid matching common schema keys or the product label in every result.
    values = [row.get(k) for k in ("id", "source", "fields", "events", "holds", "review", "choice")]
    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, (dict, list)):
            for inner in value.values() if isinstance(value, dict) else value:
                yield from strings(inner)
    return words(" ".join(strings(values)))


def day(value):
    require(isinstance(value, str) and date.fromisoformat(value).isoformat() == value,
            "Use YYYY-MM-DD.")
    return value


def markdown_bytes(source):
    require(source.suffix.lower() in (".md", ".markdown") and source.resolve() == source
            and not {".odgi", ".git"}.intersection(p.lower() for p in source.parts),
            "Choose an ordinary Markdown file outside metadata folders.")
    try:
        fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Choose a regular unlinked file.")
        raw = stream.read(4194305)
    require(len(raw) <= 4194304, "Markdown source exceeds 4 MiB.")
    return raw


def excerpt(raw, spec):
    text = raw.decode("utf-8")
    if "excerpt" not in spec:
        return dict(text=text)
    bounds = spec["excerpt"]
    require(isinstance(bounds, (tuple, list)) and len(bounds) == 2 and dgf.valid_text(bounds[0])
            and (bounds[1] is None or dgf.valid_text(bounds[1])), "Use exact literal line prefixes.")
    start, stop = bounds
    lines = text.splitlines(keepends=True)

    def anchor(prefix):
        matches = [n for n, line in enumerate(lines) if line.startswith(prefix)]
        require(prefix and len(matches) == 1, "Missing or ambiguous Markdown excerpt anchor.")
        return matches[0]

    first = anchor(start)
    end = anchor(stop) if stop is not None else len(lines)
    require(end > first, "Markdown excerpt is empty or reversed.")
    selected = "".join(lines[first:end])
    if "reviewed" in spec:
        require(digest(selected.encode("utf-8")) == spec["reviewed"], "Markdown excerpt needs human review.")
    return dict(text=selected, lines=[first + 1, end])


def markdown(spec, snapshots=None):
    spec = spec if isinstance(spec, dict) else dict(path=spec)
    require(set(spec) <= {"path", "layer", "scope", "date", "id", "history", "authority", "status",
                          "excerpt", "source", "reviewed"}
            and ("reviewed" not in spec or "excerpt" in spec),
            "Unknown source metadata.")
    path = Path(spec["path"]).absolute()
    key = spec.get("id", path.stem)
    layer, scope = spec.get("layer", "memory"), spec.get("scope", "product")
    require(layer in dgf.LAYERS and scope in ("product", "global") and dgf.valid_text(key)
            and not key.startswith("decision:"), "Check source id, scope and collection.")
    require(isinstance(spec.get("history", []), list), "Expected a list of prior snapshots.")
    snapshots = {} if snapshots is None else snapshots
    if "source" in spec:
        require(dgf.valid_text(spec["source"]), "Check source label.")
    for current, filename in [(True, path)] + [(False, p) for p in spec.get("history", [])]:
        source = Path(filename).absolute()
        if source not in snapshots:
            snapshots[source] = markdown_bytes(source)
        raw = snapshots[source]
        if raw is None:
            if current:
                return
            continue
        yield dict(id=key, layer=layer, scope=scope, source=spec.get("source", source.name),
                   revision=digest(raw), current=current, kind="markdown", fields=excerpt(raw, spec),
                   date=day(spec["date"]) if current and "date" in spec else None,
                   status=spec.get("status", "reference") if current else "historical",
                   authority=spec.get("authority", "unverified") if current else "unverified")


def native_rows(state):
    listing = dgf.run(state, SimpleNamespace(op="list", search=""), project.review)
    scope = listing["scope"]
    proposals = {r["id"]: r for r in state.get("foundation", {}).get("records", [])}
    events = defaultdict(list)
    for event in state["events"]:
        events[event["id"]].append(event)
    for key, choice in state["choices"].items():
        view = project.review(state, key)
        proposal = proposals.get(key, {})
        parent = proposal.get("parent")
        fields = {k: choice[k] for k in ("choice", "reason", "principle")}
        if proposal:
            # Match foundation.propose's rendered fields. The notebook also
            # retains private draft notes excluded from the proposed file.
            fields["notes"] = {k: proposal["notes"][k] for k in foundation.FIELDS
                               if proposal["notes"].get(k) and
                               (k != "guide" or proposal["kind"] == "guideline")}
        yield dict(id="decision:" + key, kind="decision", source="decision show " + key,
                   layer={"principle": "principles", "guideline": "guidelines"}.get(proposal.get("kind"), "memory"),
                   scope=scope, authority="project journal", revision=view["revision"], current=True,
                   fields=fields, status=choice["standing"], evidence=choice["evidence"],
                   observed=view["current"], holds=choice["holds"], events=events[key],
                   links=["decision:" + parent] if parent else [],
                   review=dgf.decision_flags(state, key, project.review))
    for layer in listing["layers"].values():
        for latest in layer:
            key = latest["id"]
            versions = [latest]
            if latest.get("previous"):
                args = SimpleNamespace(op="history", id=key)
                versions.extend(reversed(dgf.run(state, args, project.review)[:-1]))
            for i, row in enumerate(versions):
                origin = row.get("origin")
                yield dict(row, kind="dgf", source="dgf history " + key, current=i == 0,
                           scope="global" if origin else scope, authority=origin or "local record",
                           review=latest["review"] if not i else ["superseded"],
                           status="historical" if i else row.get("mode", "recorded"))


def records(product, sources, native):
    snapshots = {}
    rows = [row for spec in sources for row in markdown(spec, snapshots)]
    root_id = None
    if native:
        with locked() as state:
            require(state["name"] == product, "Choose the current project.")
            root_id = digest(encode([state["binding"], state["token"]]))
            rows.extend(dict(r, root_id=root_id) for r in native_rows(state))
    dependents = defaultdict(set)
    for row in rows:
        if row["current"]:
            for ref in set(row.get("links", [])) | set(row.get("conflicts", [])):
                dependents[ref].add(row["id"])
            if "decision" in row:
                dependents["decision:" + row["decision"]].add(row["id"])
    result = {}
    positions = defaultdict(int)
    for row in rows:
        key = row["id"]
        index = positions[key]
        require(row["current"] == (index == 0), "Assign distinct source ids.")
        require(dgf.valid_text(row["authority"]) and dgf.valid_text(row["status"]), "Check source labels.")
        positions[key] += 1
        result[key, index] = dict(dict(date=None, links=[], conflicts=[], review=[], holds=[], evidence={}),
                                  **row, product=product, dependents=sorted(dependents[key]))
    return result, root_id


class Memory:
    """One trusted local account. Product labels select snapshots, never grant access."""

    def __init__(self, path, readonly=False):
        path = Path(path).absolute()
        require(path == path.resolve(), "Use a private path without symbolic links.")
        owned(path.parent, directory=True)
        new = not readonly and not path.exists()
        if new:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        owned(path)
        require(path.stat().st_nlink == 1, "Use a dedicated cache file.")
        mode = "ro" if readonly else "rw"
        db = self.db = sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)
        try:
            db.execute("PRAGMA temp_store=MEMORY")
            if new:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE bindings(product TEXT PRIMARY KEY, root TEXT)")
                db.execute("CREATE TABLE documents(product TEXT, name TEXT, position INTEGER, "
                           "checksum TEXT, data TEXT, UNIQUE(product,name,position))")
                try:
                    db.execute("CREATE VIRTUAL TABLE terms USING fts5(body)")
                except sqlite3.OperationalError as exc:
                    if "no such module: fts5" not in str(exc):
                        raise
                db.execute("PRAGMA application_id=1329874761")
                db.commit()
            require(db.execute("PRAGMA application_id").fetchone()[0] == 1329874761,
                    "Use a dedicated Design Memory cache.")
            self.fts = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='terms'").fetchone())
        except Exception:
            db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self.db.close()

    def sync(self, product, sources, rebuild=False, *, native=False):
        """Replace one product's complete authorization set. Re-index only changed rows."""
        require(dgf.valid_text(product), "Specify a product.")
        rows, root_id = records(product, sources, native)
        changed, unchanged = set(), set()
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            if root_id:
                db.execute("INSERT OR IGNORE INTO bindings VALUES(?,?)", (product, root_id))
                prior_root, = db.execute("SELECT root FROM bindings WHERE product=?", (product,)).fetchone()
                require(prior_root == root_id, "Use a separate cache for another project root.")
            old = {(name, n): (rid, checksum) for rid, name, n, checksum in db.execute(
                "SELECT rowid,name,position,checksum FROM documents WHERE product=?", (product,))}
            removed = {name for name, n in old if n == 0 and (name, 0) not in rows}
            for key in rows.keys() | old.keys():
                row = rows.get(key)
                data = encode(row)
                checksum = digest(data)
                if key in old:
                    rid, prior = old[key]
                    if not rebuild and row and prior == checksum:
                        unchanged.add(key[0])
                        continue
                    if self.fts:
                        db.execute("DELETE FROM terms WHERE rowid=?", (rid,))
                    db.execute("DELETE FROM documents WHERE rowid=?", (rid,))
                if row:
                    rid = db.execute("INSERT INTO documents VALUES(?,?,?,?,?)",
                                     (product, *key, checksum, data.decode())).lastrowid
                    if self.fts:
                        body = " ".join(searchable(row))
                        db.execute("INSERT INTO terms(rowid,body) VALUES(?,?)", (rid, body))
                changed.add(key[0])
        return dict(changed=sorted(changed - removed), removed=sorted(removed), unchanged=len(unchanged - changed))

    def search(self, product, query="", *, id=None, layer=None, scope=None, status=None,
               since=None, until=None, history=False, conflicts=False, objections=False, limit=50,
               max_bytes=None, source=None, revision=None):
        require(dgf.valid_text(product) and isinstance(query, str) and len(query) <= 1024
                and type(limit) is int and 1 <= limit <= 1000, "Check product, query and result limit.")
        for value in (since, until):
            if value is not None:
                day(value)
        tokens = words(query)
        require(len(tokens) <= 64 and (tokens or not query.strip()), "Use 1–64 search terms.")
        sql, args = "SELECT data,checksum FROM documents WHERE product=?", [product]
        if id is not None:
            sql += " AND name=?"
            args.append(id)
        if not history:
            sql += " AND position=0"
        if self.fts and tokens:
            sql += " AND rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?)"
            args.append(" AND ".join('"' + t + '"' for t in tokens))
        filters = dict(layer=layer, scope=scope, status=status, source=source, revision=revision)
        results = []
        size = 0
        for data, checksum in self.db.execute(sql + " ORDER BY name,position", args):
            row = json.loads(data)
            require(row["product"] == product and digest(data.encode()) == checksum, "Rebuild the damaged cache.")
            if any(v is not None and row[k] != v for k, v in filters.items()):
                continue
            if since and (not row["date"] or row["date"] < since):
                continue
            if until and (not row["date"] or row["date"] > until):
                continue
            if (conflicts and not row["conflicts"]) or (objections and not row["holds"]):
                continue
            if tokens and not self.fts and not set(tokens).issubset(searchable(row)):
                continue
            size += len(data)  # encode() stores ASCII JSON.
            require(max_bytes is None or size <= max_bytes, "Narrow the search.")
            results.append(row)
            if len(results) == limit:
                break
        return results
