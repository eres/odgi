"""Local, review-only discovery over product grants. No traversal or network client."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

from .memory import words
from .store import Refusal, digest, encode

MARKER = re.compile(r"^(?:initiative|iniciativa|case study|caso de estudio|project|proyecto|epic|épica)\s*[:·—-]\s*(.+)", re.I)
DECISION = re.compile(r"\b(decisi[oó]n|decision|approved|agreed|rejected|aprobada?|aprobado|rechazad[oa])\b", re.I)
TODO = re.compile(r"\b(todo|pending|next|pendientes?|faltan?|pr[oó]ximo|por hacer|open)\b|\[ \]", re.I)
DOUBT = re.compile(r"\b(conflict\w*|unknown|uncertain|duda\w*|inciert\w*|disputed|sin confirmar)\b|\?", re.I)
GOAL = re.compile(r"^(?:goal|objective|intent|objetivo|propósito)\s*[:·—-]\s*(.+)", re.I)
CONTENT = {"content", "cases", "projects", "initiatives", "iniciativas", "case-studies"}
DOCUMENTS = {".md", ".markdown", ".txt", ".json", ".ts", ".tsx"}
SOURCE_CODE = {".ts", ".tsx"}
LIMIT = 100


def identity(name):
    return " ".join(words(name))


def aliases(name):
    return {identity(name), identity(re.split(r"\s+[—–-]\s+", name, maxsplit=1)[0])} - {""}


def sections(pin, text):
    """Yield only a matching section, never its sibling's notes."""
    path = Path(pin["source"])
    parts = [x.casefold() for x in path.parts]
    roadmap = path.stem.casefold() in {"roadmap", "initiatives", "iniciativas"}
    name = pin.get("initiative")
    if not name and len(parts) > 1 and parts[0] in CONTENT and (
            parts[0] != "content" or len(parts) > 2 or path.suffix.lower() in DOCUMENTS):
        if parts[0] == "content" and parts[1] in CONTENT:
            name = path.parts[2] if len(parts) > 3 else path.stem
        else:
            name = path.parts[1] if len(parts) > 2 else path.stem
        name = name.replace("-", " ").replace("_", " ")
        if name.casefold() in ("index", "readme", "private", "shared", "assets"):
            name = None
    if path.suffix.lower() in SOURCE_CODE:
        # Source code is evidence only. Require a named case directory or an
        # explicit grant before interpreting lines as case context.
        if pin.get("initiative") or name and len(parts) > 2 and parts[1] in CONTENT:
            yield name, [line.strip() for line in text.splitlines() if line.strip()]
        return
    if path.suffix.lower() == ".json" or text.lstrip().startswith(("{", "[{")):
        data = json.loads(text)
        collection = isinstance(data, dict) and "initiatives" in data
        if isinstance(data, dict):
            data = data.get("initiatives", [data])
        if isinstance(data, list):
            for item in data[:LIMIT]:
                if not isinstance(item, dict):
                    continue
                title = item.get("initiative") or name or item.get("name") or item.get("title")
                if isinstance(title, str) and (name or "initiative" in item or roadmap or
                                               collection or "number" in item):
                    lines = [f"{k}: {item[k]}" for k in (
                        "title", "objective", "goal", "status", "decision", "pending", "conflict", "updatedAt", "url"
                    ) if isinstance(item.get(k), str)]
                    lines.extend(str(item.get("body", "")).splitlines())
                    yield title, lines
        return
    current, lines = name, []
    for line in text.splitlines():
        clean = line.strip().lstrip("#-* ").replace("**", "")
        mark = MARKER.match(clean)
        heading = line.startswith(("## ", "# "))
        bullet = roadmap and line.startswith(("- ", "* ")) and ("**" in line or "[" in line[:4])
        short_title = line.startswith("# ") and re.match(r"[A-Z0-9]{2,12} — ", clean) and not name
        if mark or bullet or (heading and roadmap) or short_title:
            if current:
                yield current, lines
            title = mark[1] if mark else re.sub(r"^\[[ xX]\]\s*", "", clean)
            current = re.split(r"\s+[—–-]\s+|:\s+", title, maxsplit=1)[0]
            if current.casefold() in ("roadmap", "initiatives", "iniciativas", "next", "now", "later"):
                current = None
            lines = [clean]
            if current and (mark or roadmap) and title != current:
                lines.append("Objetivo · " + title[len(current):].lstrip(" :—–-"))
        elif heading and not name and not re.match(r"^(decisions?|decisiones|pending|pendientes|objetivo|goal)\b", clean, re.I):
            if current:
                yield current, lines
            current, lines = None, []
        elif current and clean:
            lines.append(clean)
    if current:
        yield current, lines


def history(pin):
    # Optional, file-scoped local Git history. Never follow a moving branch or fetch.
    return subprocess.check_output(
        ["git", "--no-replace-objects", "--literal-pathspecs", "log", "-5", "--format=%cI %H %s",
         pin["commit"], "--", pin["source"]], cwd=pin["root"], timeout=3, stderr=subprocess.DEVNULL,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")).decode().splitlines()


def collect(product, pins):
    for pin in pins:
        if pin["scope"] != "product":
            continue
        if pin.get("kind"):
            if pin.get("layer") == "memory" or pin["kind"] == "decision":
                yield pin, "\n".join(str(v) for v in pin["fields"].values())
            continue
        yield pin, None
    general = product["contexts"]["product"]
    for item in general["sources"]:
        yield dict(item, source=item["name"]), item["text"]
    for key, item in general["artifacts"].items():
        v = item["versions"][-1]
        yield dict(id=key, source=item["name"], **v), item["name"] + "\n" + v["text"]


def scan(product, pins, read_pin):
    groups, gaps = {}, []
    for i, (pin, text) in enumerate(collect(product, pins)):
        if i >= LIMIT:
            gaps.append("Límite de fuentes alcanzado.")
            break
        try:
            if text is None:
                if pin.get("media"):
                    if not pin.get("initiative"):
                        continue
                    read_pin(pin)
                    text = pin["status"]
                else:
                    text = read_pin(pin)
            source = {k: pin[k] for k in ("id", "source", "revision", "commit", "date", "status") if k in pin}
            if len(text) > 200000 or "\0" in text:
                raise ValueError
            if pin.get("history") and "commit" in pin:
                try:
                    commits = history(pin)
                except (OSError, ValueError, subprocess.SubprocessError):
                    commits = []
                    gaps.append(pin["id"] + " · historial Git no disponible")
                if commits:
                    source["date"] = commits[0].split()[0]
                    source["history"] = [line[:350] for line in commits]
            for name, lines in sections(pin, text):
                name = " ".join(name.split())
                key = identity(name)
                if not key or len(name) > 120 or not name.isprintable():
                    continue
                if key not in groups and len(groups) >= LIMIT:
                    gaps.append("Límite de sugerencias alcanzado.")
                    break
                row = groups.setdefault(key, dict(name=name, sources=[], evidence=[], decisions=[], pending=[],
                                                   doubts=[], goals=[], statuses=[], dates=[]))
                if source not in row["sources"]:
                    row["sources"].append(source)
                if source.get("status") == "Cambió desde la adopción":
                    row["doubts"].append("Cambio de revisión · " + pin["source"])
                if source.get("date"):
                    row["dates"].append(source["date"])
                if pin.get("review"):
                    row["doubts"].append("Revisar " + pin["id"] + " · " + ", ".join(pin["review"]))
                if pin.get("kind") == "decision":
                    row["decisions"].append(pin["status"] + " · " + pin["fields"]["choice"][:300])
                for line in lines + source.get("history", []):
                    line = line.strip()[:350]
                    line.encode()
                    if not line or "\0" in line:
                        continue
                    goal = GOAL.match(line)
                    if goal:
                        row["goals"].append(goal[1])
                    if re.match(r"^(status|estado)\s*:", line, re.I):
                        row["statuses"].append(line.split(":", 1)[1].strip())
                    if line.startswith(name + " — "):
                        row["dates"].extend(re.findall(r"\((\d{4}-\d{2}-\d{2})\)", line))
                    if re.match(r"^(updatedAt|fecha|updated)\s*:", line, re.I):
                        row["dates"].append(line.split(":", 1)[1].strip())
                    for field, pattern in (("evidence", None), ("decisions", DECISION), ("pending", TODO), ("doubts", DOUBT)):
                        if (not pattern or pattern.search(line)) and len(row[field]) < 8 and line not in row[field]:
                            row[field].append(line)
        except (OSError, ValueError, RuntimeError, Refusal, RecursionError, subprocess.SubprocessError):
            gaps.append(pin["id"] + " · sin acceso, formato incompatible o revisión cambiada")
    return groups, list(dict.fromkeys(gaps))


def latest(values):
    dates = []
    for value in values:
        try:
            date = datetime.fromisoformat(value.replace("Z", "+00:00"))
            dates.append((date.replace(tzinfo=date.tzinfo or timezone.utc).astimezone(timezone.utc), value))
        except (ValueError, OverflowError):
            pass
    return max(dates)[1] if dates else "Sin fecha verificable"


def discover(product, pins, read_pin):
    groups, gaps = scan(product, pins, read_pin)
    candidates = []
    saved = product.get("discovery", {})
    for key, row in groups.items():
        if key in words(product.get("name", "")) and all(
                s["source"].startswith("projects/" + key + "/") for s in row["sources"]):
            continue
        for field in ("goals", "statuses"):
            values = list(dict.fromkeys(row.pop(field)))
            if len(values) > 1:
                row["doubts"].append("Contrastar · " + " / ".join(values[:5]))
            row["objective" if field == "goals" else "status"] = (
                values[0] if len(values) == 1 else ("Por aclarar" if field == "goals" else "Por revisar"))
        if len(row["status"]) > 120:
            row["doubts"].append("Estado citado · " + row["status"])
            row["status"] = "Por revisar"
        row["activity"] = latest(row.pop("dates"))
        row["doubts"] = list(dict.fromkeys(row["doubts"]))[:10]
        row["doubts"].append("Verificar alcance, vigencia y autoridad antes de aceptar.")
        previous = saved.get(key, {})
        matches = [i for i, c in product["contexts"].items() if i != "product" and
                   aliases(row["name"]) & aliases(c["name"])]
        target = previous.get("target")
        revision = digest(encode(row))
        state = previous.get("state", "new")
        if target and revision != previous["revision"]:
            state = "changed"
        row.update(key=key, revision=revision, state=state, matches=matches, target=target)
        row["summary"] = summary(row)
        candidates.append(row)
    for key, record in saved.items():
        if key not in groups and record.get("target"):
            gaps.append(product["contexts"][record["target"]]["name"] + " · sin señal actual. Se conserva el contexto.")
    return dict(candidates=candidates, gaps=gaps)


def current(product, context, target):
    linked = {row["artifact"] for row in product.get("discovery", {}).values()
              if row.get("target") == target and row.get("artifact") in context["artifacts"]}
    key = next((item["id"] for item in reversed(context["updates"]) if item["id"] in linked), None)
    if key:
        versions = context["artifacts"][key]["versions"]
        return dict(versions[-1], version=len(versions))
    message = next((m for m in reversed(context["messages"]) if m["author"] == "recovery"), None)
    return dict(message, version=1) if message else None


def summary(row):
    parts = [row["name"], "Objetivo · " + row["objective"], "Estado sugerido · " + row["status"],
             "Última actividad documentada · " + row["activity"]]
    for label, field in (("Evidencia", "evidence"), ("Decisiones citadas por verificar", "decisions"),
                         ("Pendientes", "pending"), ("Incertidumbres", "doubts")):
        parts.append(label + "\n" + ("\n".join(row[field]) or "Sin datos"))
    parts.append("Fuentes\n" + "\n".join(f'{s["id"]} · {s["source"]} · {s.get("commit", "")} {s["revision"]}'
                                          for s in row["sources"]))
    return "\n\n".join(parts)
