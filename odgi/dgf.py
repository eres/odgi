"""Local design governance. Records describe practice. Core retains decision authority."""
import json
import sys
from .store import Refusal, atomic, digest, encode, location, observe, owned, require
from .exchange import identifier

LAYERS = {
    "principles": "intent affected tradeoff",
    "guidelines": "task behavior exception",
    "patterns": "situation alternatives composition",
    "system": "element specification usage",
    "contracts": "component when avoid states accessibility",
    "evaluation": "question expected observed",
    "memory": "question alternatives rationale outcome",
    "learning": "lesson applies limits counterevidence next_test",
}
BASE = [
    "Preserve original intent and separate observation from interpretation.",
    "Identify authority, scope and the exact revision before applying a rule.",
    "Relate interaction choices to affected people, alternatives and trade-offs.",
    "Verify the rendered outcome and preserve evidence of disagreement.",
    "Treat lessons as conditional until an authorized decision adopts them.",
]


def commands(sub, top):
    group = sub(top, "dgf", "Work with the local Base DGF").add_subparsers(dest="op", required=True)
    sub(group, "schema", "Inspect the method and record fields")
    sub(group, "init", "Name a framework without changing prior records", "scope name").add_argument(
        "--rename", action="store_true")
    sub(group, "list", "Read current records and linked decision status").add_argument("--search", default="")
    sub(group, "history", "Read all versions of one record", "id")
    sub(group, "put", "Append one JSON record from stdin")
    sub(group, "check", "Inspect evidence, dependencies and explicit conflicts")
    sub(group, "share", "Print one approved criterion for a named project", "id target").add_argument(
        "--confirm", action="store_true", required=True)
    adoption = sub(group, "adopt", "Pin a reviewed shared criterion from stdin", "mode")
    adoption.add_argument("--previous")
    adoption.add_argument(
        "--confirm", action="store_true", required=True)


def valid_text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 8192 and all(
        c.isprintable() or c in '\n\t' for c in value)


def incoming():
    raw = sys.stdin.buffer.read(131073)
    require(len(raw) <= 131072, "Record too large.")
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "Duplicate JSON key.")
        return dict(pairs)
    data = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(data, dict), "Expected a JSON object.")
    return data


def decision_flags(state, key, review, recorded=None):
    view = review(state, key)
    flags = []
    if view["standing"] != "decided" or view["holds"] or view["renewal_required"]:
        flags.append("decision_pending")
    committed = next((e["files"] for e in reversed(state["events"])
                      if e["id"] == key and e["action"] == "commit"), None)
    if ((recorded is not None and recorded != basis(state, key, view))
            or not view.get("source_current", True)
            or (view["standing"] == "decided" and committed != view["current"])):
        flags.append("decision_changed")
    if view["product"]["finding"] not in ("pass", "unconfigured"):
        flags.append("product_check")
    return flags


def inspect(row, state, review):
    key = row.get("decision")
    flags = decision_flags(state, key, review, row["basis"]) if key else []
    for path, sha in row.get("evidence", {}).items():
        try:
            data = observe(path)
        except (OSError, RuntimeError, Refusal):
            data = None
        if data is None or digest(data) != sha:
            flags.append("evidence_changed")
    return sorted(set(flags))


def basis(state, key, view):
    events = [e for e in state["events"] if e["id"] == key]
    return digest(encode([events, view["current"]]))


def run(state, a, review, *, packet=None):
    if a.op == "schema":
        return dict(method=BASE, layers={k: v.split() for k, v in LAYERS.items()},
                    required=["id", "layer", "fields"], optional=["decision", "files", "links", "conflicts", "previous"])
    path = location().with_suffix(".dgf")
    exists = path.exists()
    if exists:
        owned(path)
        checksum, _, data = path.read_bytes().partition(b"\n")
        require(checksum == digest(data).encode(), "Restore the DGF backup.")
        db = json.loads(data)
        require(db["token"] == state["token"], "Restore the matching DGF backup.")
    else:
        db = dict(token=state["token"], name=state["name"], scope="product", records=[], names=[])
    rows = db["records"]
    latest = {r["id"]: r for r in rows}

    def persist():
        data = encode(db)
        atomic(path, digest(data).encode() + b"\n" + data, replace=exists)

    def append(row):
        old = latest.get(row["id"])
        require(row.get("previous") == (old and old["revision"]), "Review the current record revision.")
        row["revision"] = digest(encode(row))
        rows.append(row)
        persist()
        return row

    if a.op == "init":
        require(a.scope in ("global", "product") and valid_text(a.name), "Choose global or product and a name.")
        require(not exists or (a.rename and db["scope"] == a.scope), "Use --rename within the current scope.")
        db.update(scope=a.scope, name=a.name)
        db["names"].append(a.name)
        persist()
        return dict(scope=a.scope, name=a.name, layers=list(LAYERS))
    if a.op == "history":
        require(a.id in latest, "Unknown record.")
        return [r for r in rows if r["id"] == a.id]
    if a.op == "put":
        item = incoming()
        require(set(item) <= {"id", "layer", "fields", "links", "files", "decision", "previous", "conflicts"},
                "Unknown record attribute.")
        key, layer, fields = item.get("id"), item.get("layer"), item.get("fields")
        require(isinstance(key, str) and identifier(key) and layer in LAYERS, "Invalid id or layer.")
        require(key not in latest or (latest[key]["layer"] == layer and "origin" not in latest[key]),
                "Use a new id for another layer or a local specialization.")
        require(isinstance(fields, dict) and set(fields) == set(LAYERS[layer].split())
                and all(map(valid_text, fields.values())), "Use the fields in dgf schema.")
        for kind in ("links", "conflicts", "files"):
            values = item.get(kind, [])
            require(isinstance(values, list) and all(map(valid_text, values)), "Expected a list of names.")
        refs = set(item.get("links", []) + item.get("conflicts", []))
        require(key not in refs and refs <= latest.keys(), "Choose existing related records.")
        item["references"] = {k: latest[k]["revision"] for k in refs}
        old = latest.get(key)
        if old and set(old.get("conflicts", [])) - set(item.get("conflicts", [])):
            decision = item.get("decision")
            require(decision in state["choices"] and decision != old.get("decision")
                    and not decision_flags(state, decision, review),
                    "Link a separate decided disposition before removing a conflict.")
        if layer == "learning":
            require(any(latest[k]["layer"] == "memory" for k in item.get("links", [])),
                    "Link a memory case to a conditional lesson.")
        if "decision" in item:
            d = item["decision"]
            require(d in state["choices"], "Unknown project decision.")
            item["basis"] = basis(state, d, review(state, d))
        item["evidence"] = {}
        for name in item.pop("files", []):
            data = observe(name)
            require(data is not None, "Missing evidence.")
            item["evidence"][name] = digest(data)
        return append(item)
    if a.op == "adopt":
        packet = incoming() if packet is None else packet
        require(db["scope"] == "product" and a.mode in ("reference", "adopted", "mandate"),
                "Choose reference, adopted or mandate in a product.")
        require(set(packet) == {"origin", "target", "id", "revision", "layer", "fields", "choice"}
                and packet["target"] == state["name"] and packet["layer"] in list(LAYERS)[:5]
                and all(valid_text(packet[k]) for k in ("origin", "choice", "revision", "id"))
                and identifier(packet["id"]) and isinstance(packet["fields"], dict)
                and set(packet["fields"]) == set(LAYERS[packet["layer"]].split())
                and all(map(valid_text, packet["fields"].values())), "Invalid or out-of-scope criterion.")
        old = latest.get(packet["id"])
        if old:
            require(old.get("origin") == packet["origin"] and old.get("mode") == a.mode
                    and old["layer"] == packet["layer"] and old["revision"] == a.previous,
                    "Review the existing source, mode and revision first.")
        return append(dict(previous=a.previous, id=packet["id"], layer=packet["layer"], fields=packet["fields"],
                           origin=packet["origin"], pinned=packet["revision"], mode=a.mode, choice=packet["choice"]))

    issues = {k: inspect(r, state, review) for k, r in latest.items()}
    for k, row in latest.items():
        for ref, rev in row.get("references", {}).items():
            if latest[ref]["revision"] != rev:
                issues[k].append("review_revision:" + ref)
        for ref in row.get("conflicts", []):
            issues[k].append(("difference:" if latest[ref].get("mode") == "reference" else "conflict:") + ref)
    dirty = {k for k, flags in issues.items() if flags}
    while True:
        more = {k for k, r in latest.items() if dirty.intersection(r.get("references", {}))} - dirty
        if not more:
            break
        for k in more:
            issues[k].append("review_dependencies")
        dirty.update(more)
    if a.op == "share":
        row = latest.get(a.id)
        require(db["scope"] == "global" and identifier(a.target) and row and row.get("decision")
                and not issues[a.id] and row["layer"] in list(LAYERS)[:5], "Review the global criterion first.")
        decision = state["choices"][row["decision"]]
        require(not any(d["holds"] for d in state["choices"].values())
                and any(decision["evidence"].get(name) == sha and
                        (observe(name) or b"").strip() == encode(row["fields"])
                        for name, sha in row["evidence"].items()),
                "Attach the criterion document to the decision before sharing.")
        return dict(origin=state["name"], target=a.target, choice=decision["choice"],
                    **{k: row[k] for k in ("id", "layer", "revision", "fields")})
    if a.op == "check":
        return dict(project=state["name"], review={k: v for k, v in issues.items() if v},
                    coverage="Declared relationships and observed revisions only")
    result = {layer: [] for layer in LAYERS}
    for k, row in latest.items():
        if a.search.casefold() in json.dumps(row, ensure_ascii=False).casefold():
            result[row["layer"]].append(dict(row, review=issues[k]))
    return dict(project=state["name"], name=db["name"], scope=db["scope"], layers=result)
