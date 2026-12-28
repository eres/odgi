"""Optional project notebook. Only ordinary project decisions can confer standing."""
from types import SimpleNamespace

from . import project, store
from .store import digest, encode, require

FIELDS = {
    "intent": "Intent", "people": "People", "protect": "What matters", "edge": "Boundary case",
    "cost": "Sacrifice", "first": "One solution", "second": "Another solution",
    "interpretation": "Interpretation", "text": "Proposed principle", "scope": "Scope",
    "reason": "Reason", "test": "Evaluation question", "guide": "Proposed guideline",
}


def notebook(state):
    book = state.get("foundation", dict(notes={}, records=[], step="intent", original=None, log=[]))
    return dict(book, stamp=digest(encode([state["token"], book, len(state["events"])])))


def write(state, q):
    book = notebook(state)
    require(q["stamp"] == book.pop("stamp"), "Changed elsewhere. Copy your note, then refresh.")
    step = q["step"]
    require(step in FIELDS or step == "review", "Unknown step.")
    book["step"] = step
    if q["action"] == "fork":
        require(q.get("ack") is True, "Review the draft change first.")
        source = next((r for r in book["records"] if r["id"] == q["id"]), None)
        require(source, "Missing proposal.")
        book["log"].append(dict(outcome="Saved before editing", why="Opened another revision", notes=book["notes"]))
        book["notes"] = dict(source["notes"])
        book["parent"] = source["parent"] or source["id"]
        if source["kind"] == "principle":
            book["notes"].pop("guide", None)
    elif q["action"] == "note":
        key, value = q["field"], q["value"]
        require(key in FIELDS and isinstance(value, str) and "\0" not in value and
                len(value) <= (512 if key in ("text", "reason", "guide") else 3000),
                "Use up to 512 characters for a decision or reason and 3000 for other notes.")
        if key == "intent" and value.strip() and book["original"] is None:
            book["original"] = value
        if key == "guide":
            book["parent"] = q.get("parent", "")
        book["notes"][key] = value
    else:
        require(q["outcome"] in ("Deferred", "Rejected") and q["why"].strip(), "Give a reason.")
        book["log"].append(dict(outcome=q["outcome"], why=q["why"], notes=book["notes"]))
    state["foundation"] = book
    store.save(state)
    return notebook(state)


def quote(value):
    return "\n".join("    " + line for line in value.split("\n"))


def propose(state, q):
    book = notebook(state)
    require(q["stamp"] == book.pop("stamp"), "Notes changed. Refresh and review again.")
    notes = book["notes"]
    kind = q["kind"]
    require(kind in ("principle", "guideline"), "Choose a proposal type.")
    key = "text" if kind == "principle" else "guide"
    for field in (key, "scope", "reason", "test"):
        require(notes.get(field, "").strip(), "Complete " + FIELDS[field].lower() + " before proposing.")
    parent = ""
    if kind == "guideline":
        parent = q["parent"]
        source = next((r for r in book["records"] if r["id"] == parent), None)
        require(source and source["kind"] == "principle" and
                state["choices"][parent]["standing"] == "decided" and
                project.review(state, parent)["source_current"], "Review the adopted principle first.")
        require(all(notes.get(k) == source["notes"].get(k) for k in ("text", "scope", "reason", "test")),
                "Scope, reason or principle changed. Review a new principle first.")
    number = len(book["records"]) + 1
    while True:
        name = f"{kind}-{number}"
        path = f"governance/{name}.md"
        file = store.local(path)
        if name not in state["choices"] and not file.exists() and path not in project.documents(state):
            break
        number += 1
    require(not state["rule"] or store.independent(state["rule"][0], [path]), "Reserved observation path.")
    body = f"# Proposed {kind} · {name}\n\nCheck the latest project decision before use.\n"
    if parent:
        body += f"\nApplies to {parent}.\n"
    for k, label in FIELDS.items():
        if k == "guide" and kind == "principle":
            continue
        if notes.get(k):
            body += f"\n## {label}\n\n{quote(notes[k])}\n"
    raw = body.encode()
    require(len(raw) <= 262144, "Shorten the notes.")
    proof = digest(encode([q["stamp"], path, body]))
    if q["action"] == "outline":
        return dict(path=path, body=body, proof=proof)
    require(q["proof"] == proof and q["ack"] is True, "Review the file preview again.")
    # Older clients cannot enforce source and parent checks. Preserve the
    # existing renewal policy while refusing mixed-version writes.
    if state["version"] in (1, 2):
        require(q.get("upgrade") is True, "Confirm Foundation custody compatibility.")
        state["version"] += 2
    file.parent.mkdir(parents=True, exist_ok=True)
    store.atomic(file, raw)
    book["records"].append(dict(id=name, kind=kind, notes=notes, parent=parent, hash=digest(raw)))
    if kind == "principle":
        book["parent"] = name
        book["notes"] = dict(notes)
        book["notes"].pop("guide", None)
    book["step"] = "review"
    state["foundation"] = book
    return project.decide(state, SimpleNamespace(cmd="decision", op="add", id=name,
                          principle=path, choice=notes[key], reason=notes["reason"]))
