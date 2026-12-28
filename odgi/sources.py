"""Explicit local research sources. No document is a decision or an instruction."""
import base64
import binascii
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import unicodedata

from .store import Refusal, digest, encode, require, save

LIMIT = 6 * 1024 * 1024
TOTAL = 12 * 1024 * 1024
EXTENSIONS = {".md", ".markdown", ".txt", ".json", ".csv", ".pdf", ".png", ".jpg", ".jpeg"}
EXCLUDED = {"node_modules", "vendor", "dist", "target", "out", "build", "coverage", "__pycache__",
            "venv", "env", "tmp", "logs", "cache", "generated", "bower_components", "packages-lock",
            "package-lock.json", "composer.lock", "pods", "deriveddata", "backups", "artifacts"}
SENSITIVE = re.compile(r"(^|[-_. /])(private|personal|secrets?|passwords?|passwd|credentials?|tokens?|"
                       r"api[-_]?keys?|keys?|auth|cookies?|sessions?|contacts?|accounts?|billing|"
                       r"confidential|customers?|users?|id_rsa|id_ed25519|service[-_]?account|"
                       r"config|settings|secreto|privado|backup)([-_. /]|$)", re.I)
RULES = [
    ("Principles", r"princip|guideline|commitment|values|pautas"),
    ("Decisions", r"decision|adr[-/]|rationale|tradeoff"),
    ("Evidence", r"eviden|observ|audit|test[-_ ]result|screenshot|captura"),
    ("Research", r"research|investig|interview|study|usability"),
    ("Product", r"product|roadmap|brief|mvp|readme|vision|editorial|experience|requirements"),
]
CATEGORIES = [label for label, _ in RULES] + ["Other"]
KINDS = ["Observation", "Interpretation", "Open question"]


def allowed(name):
    return (isinstance(name, str) and 0 < len(name) <= 768 and name.isprintable()
            and "\\" not in name and all(p and not p.startswith(".") and
            p.casefold() not in EXCLUDED for p in name.split("/"))
            and not SENSITIVE.search(unicodedata.normalize("NFKC", name))
            and Path(name).suffix.lower() in EXTENSIONS)


def classify(name):
    for label, pattern in RULES:
        match = re.search(pattern, name, re.I)
        if match:
            return label, match[0]
    return "Other", ""


def catalog():
    """Names only. Work is bounded even on a large checkout."""
    files, skipped, remaining = [], 0, 12000
    queue = [(Path.cwd(), "")]
    while queue and remaining > 0 and len(files) < 500:
        directory, prefix = queue.pop(0)
        try:
            if directory.resolve() != directory:
                continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    remaining -= 1
                    if remaining <= 0 or len(files) >= 500:
                        break
                    name = prefix + entry.name
                    if (entry.name.startswith(".") or entry.name.casefold() in EXCLUDED
                            or SENSITIVE.search(name) or entry.is_symlink()):
                        skipped += 1
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if name.count("/") < 9:
                            queue.append((Path(entry.path), name + "/"))
                    elif allowed(name):
                        info = entry.stat(follow_symlinks=False)
                        if usable(info):
                            category, match = classify(name)
                            files.append(dict(name=name, category=category, match=match, size=info.st_size))
                        else:
                            skipped += 1
        except (OSError, RuntimeError):
            skipped += 1
    return dict(files=sorted(files, key=lambda f: (f["category"] == "Other", f["name"].casefold())),
                skipped=skipped, limited=remaining <= 0 or len(files) >= 500)


def usable(info):
    return (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1
            and info.st_mode & stat.S_IRUSR and 0 < info.st_size <= LIMIT)


def read(name):
    require(allowed(name), "Unsupported or excluded source.")
    # Resolve every component relative to an open directory, never through a link.
    fd = os.open(".", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in name.split("/")[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        leaf = name.split("/")[-1]
        info = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
        require(usable(info), "Choose a readable, owned file up to 6 MiB without links.")
        with os.fdopen(os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as f:
            actual = os.fstat(f.fileno())
            require(usable(actual) and os.path.samestat(info, actual), "Source changed during review.")
            data = f.read(LIMIT + 1)
            require(len(data) == actual.st_size, "Source changed during review.")
            return data
    finally:
        os.close(fd)


def contents(item):
    if item["mode"] == "reference":
        return read(item["name"])
    require(item["mode"] == "copy", "Unknown source type.")
    try:
        return base64.b64decode(item["bytes"], validate=True)
    except (binascii.Error, ValueError):
        raise Refusal("Unreadable copy.") from None


def preview(item):
    name = item["name"]
    require(allowed(name), "Unsupported or excluded source.")
    raw = contents(item)
    require(0 < len(raw) <= LIMIT, "Choose a nonempty file up to 6 MiB.")
    suffix = Path(name).suffix.lower()
    category, match = classify(name)
    result = dict(name=name, size=len(raw), hash=digest(raw), mode=item["mode"], category=category, match=match)
    if suffix == ".pdf":
        require(re.match(rb"%PDF-[12]\.\d", raw), "Invalid PDF header.")
        result["pdf"] = raw[:8].decode()
        result["pages"] = len(re.findall(rb"/Type\s*/Page\b", raw))
    elif suffix in (".jpg", ".jpeg", ".png"):
        png = suffix == ".png"
        require(raw.startswith(b"\x89PNG\r\n\x1a\n" if png else b"\xff\xd8\xff"), "Invalid image header.")
        result["image"] = ("data:image/png;base64," if png else "data:image/jpeg;base64,") + base64.b64encode(raw).decode()
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeError:
            raise Refusal("Choose a UTF-8 text file.") from None
        require("\x00" not in text, "Binary text is unsupported.")
        require(not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:ghp_|github_pat_|sk-)[\w-]{16,}|"
                              r"(?i:[\"']?(?:api[_-]?key|password|access[_-]?token|client[_-]?secret)[\"']?\s*[:=]\s*\S+)", text),
                "Possible credentials. Use a cleared excerpt instead.")
        result.update(text=text[:12000], truncated=len(text) > 12000)
    return result


def stamp(state):
    return digest(encode([state["token"], state.get("source_version", 0)]))


def inventory(state):
    items = []
    for item in state.get("sources", []):
        view = {k: v for k, v in item.items() if k != "bytes"}
        if item["mode"] == "reference":
            try:
                status = "Available" if digest(read(item["name"])) == item["hash"] else "Changed"
            except (OSError, Refusal, RuntimeError):
                status = "Unavailable"
        else:
            status = "Saved copy"
        items.append(dict(view, status=status))
    return dict(items=items, stamp=stamp(state))


def dispatch(state, q):
    action = q["action"]
    items = state.get("sources", [])
    if action == "browse":
        return catalog()
    if action == "inspect-source":
        if not q.get("id"):
            return preview(q)
        item = next((i for i in items if i["id"] == q["id"]), None)
        require(item, "Source no longer available.")
        result = preview(item)
        require(item["hash"] == result["hash"], "Source changed. Review a replacement before using it.")
        return result
    require(q.get("ack") is True and q["stamp"] == stamp(state), "Review the current source list first.")
    target = q.get("target")
    retained = [i for i in items if i["id"] != target]
    require(not target or len(retained) < len(items), "Unknown source.")
    rows = json.loads(q["rows"])
    require(isinstance(rows, list) and (0 <= len(rows) <= 1 if target else 0 < len(rows) <= 30),
            "Choose up to 30 sources. Replace one at a time.")
    for row in rows:
        require(isinstance(row, dict) and all(isinstance(v, str) for v in row.values()), "Invalid source.")
        checked = preview(row)
        require(checked["hash"] == row["hash"], "Source changed. Review the new content first.")
        require(row["category"] in CATEGORIES and row["kind"] in KINDS and len(row["note"]) <= 3000,
                "Check the category and note (up to 3000 characters).")
        require(not any(i["hash"] == checked["hash"] or (i["mode"] == row["mode"] and
                        i["name"] == row["name"]) for i in retained), "Already included. Remove duplicates or replace the existing source.")
        saved = {k: checked[k] for k in ("name", "hash", "size", "mode", "match")}
        saved.update(id=secrets.token_hex(12), category=row["category"], kind=row["kind"], note=row["note"])
        if row["mode"] == "copy":
            saved["bytes"] = row["bytes"]
        retained.append(saved)
    require(len(retained) <= 80 and sum(i["size"] for i in retained) <= TOTAL,
            "Keep up to 80 sources and 12 MiB per project. Use smaller excerpts.")
    state.update(sources=retained, source_version=state.get("source_version", 0) + 1)
    state.pop("turn", None)
    save(state)
    return inventory(state)


def choose_project():
    """Pick a separate root locally. Web requests never choose process paths."""
    if sys.platform == "darwin":
        command = ["/usr/bin/osascript", "-e", 'POSIX path of (choose folder with prompt "Open or create a trusted ODGI project folder")']
    elif Path("/usr/bin/zenity").is_file():
        command = ["/usr/bin/zenity", "--file-selection", "--directory", "--title=Open a trusted ODGI project folder"]
    else:
        raise Refusal("No desktop folder picker. Open ODGI from the project folder with the launcher.")
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        return dict(opened=False)
    path = Path(result.stdout.removesuffix("\n"))
    require(path.is_absolute() and path.is_dir() and path.resolve() != Path.home().resolve(), "Select a project folder.")
    app = Path(sys.argv[0]).resolve()
    require(app.is_file() and app.read_bytes().startswith(b"#!/bin/sh"), "Open the installed app first.")
    subprocess.Popen([sys.executable, "-IB", str(app), "ui"], cwd=path, stdin=subprocess.DEVNULL)
    return dict(opened=True)


def classify_selection(q):
    names = json.loads(q["names"])
    require(isinstance(names, list) and len(names) <= 5000, "Choose a smaller folder.")
    results = []
    for i, name in enumerate(names):
        if allowed(name):
            category, match = classify(name)
            results.append(dict(index=i, name=name, category=category, match=match))
    return results


def context(state, selection):
    """Bind one optional question to current, explicitly selected material."""
    ids = json.loads(selection)
    require(isinstance(ids, list) and 1 <= len(ids) <= 5, "Select one to five sources.")
    by_id = {s["id"]: s for s in state.get("sources", [])}
    for key in ids:
        item = by_id.get(key)
        require(item and digest(contents(item)) == item["hash"], "Source changed. Review it again.")
    return dict(revision=digest(encode([stamp(state), ids, len(state["events"])])))
