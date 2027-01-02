"""ODGI local project workflow. Run at the project root."""
import argparse
from pathlib import Path
import json
import os
import sys

from .exchange import decode, exchange, identifier, prose
from .store import (Refusal, digest, encode, independent, initialize, location, locked,
                    observe, require, save)


def commands():
    parser = argparse.ArgumentParser(prog="odgi", description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version="ODGI 0.2 (Core history 0.4)")
    parser.add_argument("--json", action="store_true", help="compact JSON output")
    top = parser.add_subparsers(dest="cmd", required=True)

    def sub(group, name, help_text, fields=""):
        p = group.add_parser(name, help=help_text, description=help_text, allow_abbrev=False)
        for field in fields.split():
            p.add_argument(field)
        return p

    workspace = sub(top, "workspace", "Open the private product and initiative workspace")
    workspace.add_argument("--port", type=int, default=3881)
    workspace.add_argument("--allow", type=Path, action="append", default=[])
    workspace.add_argument("--model", action="append", default=[])
    workspace.add_argument("--ollama-origin", action="append", default=[], metavar="http://127.0.0.1:PORT",
                           help="Authorize an additional Ollama instance on this server's loopback interface")
    ui = sub(top, "ui", "Open this project in a private loopback session")
    ui.add_argument("--port", type=int, default=0)
    ui.add_argument("--no-open", action="store_true")
    init = sub(top, "init", "Preview and create or map editable project documents")
    source = init.add_mutually_exclusive_group()
    source.add_argument("--name", help="use starter prompts with this project ID")
    source.add_argument("--config", help="relative JSON plan or - for stdin")
    init.add_argument("--dry-run", action="store_true")
    init.add_argument("--yes", action="store_true", help="apply without confirmation")
    sub(top, "create", "Start a project without templates", "name")
    sub(top, "review-policy", "Inspect or enable renewed independent review").add_argument(
        "--require-renewal", action="store_true", help="Upgrade custody permanently to require review of changed resolutions")
    sub(top, "doctor", "Verify local custody and show backup location")
    sub(top, "status", "Show choices, holds and current check")
    sub(top, "history", "Print the local decision journal").add_argument("--markdown", action="store_true")
    sub(top, "validate", "Check snapshot shape only", "file")
    choices = sub(top, "decision", "Manage human decisions").add_subparsers(dest="op", required=True)
    sub(choices, "list", "List choices and holds")
    sub(choices, "show", "Inspect the current review revision", "id")
    sub(choices, "add", "Propose a choice linked to a principle", "id principle choice reason")
    sub(choices, "challenge", "Reopen and block", "id objection")
    sub(choices, "revise", "Change the proposal, keeping all holds", "id choice reason")
    for op, help_text, fields, flag in (
        ("renew", "Record renewed independent review after changes", "id disposition", "--reviewed"),
        ("resolve", "Record an independent human disposition of every hold", "id disposition", "--reviewed"),
        ("commit", "Confirm choice, alternatives, evidence and responsibility", "id", "--confirm")):
        p = sub(choices, op, help_text, fields)
        p.add_argument("--at", required=True, help="revision from decision show")
        p.add_argument(flag, action="store_true", required=True)
    evidence = sub(top, "evidence", "Attach observed files").add_subparsers(dest="op", required=True)
    sub(evidence, "add", "Record file and digest", "id file")
    p = sub(top, "check", "Compare a local UTF-8 result with expected text")
    p.add_argument("--set", nargs=2, metavar=("FILE", "EXPECTED"))
    p = sub(top, "export", "Preview or authorize one decided snapshot", "id audience purpose")
    p.add_argument("--authorize", metavar="SHA256")
    p.add_argument("--snapshot", help="reissue an earlier approved ID after a failed handoff")
    p = sub(top, "withdraw", "Block this received release scope locally", "file source purpose")
    p.add_argument("--sha256", required=True, help="identify an exact previously received file")
    for op in ("import", "read"):
        p = sub(top, op, "Check current clearance and " + op + " history", "file source purpose")
        p.add_argument("--authorize", metavar="SHA256", required=True)
    from .advice import register
    register(top, sub)
    from . import dgf
    dgf.commands(sub, top)
    return parser


def file_hash(name):
    try:
        data = observe(name)
    except (OSError, Refusal, RuntimeError):
        return None
    return digest(data) if data is not None else None


def documents(state):
    return [*state.get("mapped", []), *state["plan"].get("documents", {}), *(d["principle"] for d in state["choices"].values())]


def product(state):
    rule = state["rule"]
    if not rule:
        return {"finding": "unconfigured"}
    name, expected = rule
    try:
        data = observe(name) if independent(name, documents(state)) else None
    except (OSError, Refusal, RuntimeError):
        data = None
    finding = "indeterminate" if data is None else (
        "pass" if data in (expected.encode(), expected.encode() + b"\n") else "fail")
    return dict(file=name, expected=expected, finding=finding, sample=digest(data) if data is not None else None)


def held(state):
    return any(item["holds"] for item in state["choices"].values())


def renewal_enabled(state):
    return state["version"] in (2, 4)


def basis(view):
    fields = ("choice", "reason", "principle", "evidence", "current", "product")
    return digest(encode({name: view[name] for name in fields}))


def foundation_basis(state, key, files):
    """Bind amendments and dependent guidelines to the exact reviewed source."""
    records = state.get("foundation", {}).get("records", [])
    record = next((r for r in records if r["id"] == key), None)
    if record is None:
        return {}
    choice = state["choices"][key]
    notes = record["notes"]
    valid = (choice["choice"] == notes["text" if record["kind"] == "principle" else "guide"]
             and choice["reason"] == notes["reason"]
             and files[choice["principle"]] == record["hash"])
    if record["parent"]:
        parent = state["choices"][record["parent"]]
        path = parent["principle"]
        files[path] = file_hash(path)
        valid = (valid and parent["standing"] == "decided" and
                 foundation_basis(state, record["parent"], files)["source_current"])
    return dict(source_current=valid)


def review(state, key):
    d = state["choices"][key]
    files = {path: file_hash(path) for path in [d["principle"], *d["evidence"]]}
    source = foundation_basis(state, key, files)
    view = dict(d, **source, project=state["name"], id=key, current=files,
                product=product(state), sequence=len(state["events"]))
    last = next((e for e in reversed(state["events"])
                 if e["id"] == key and e["action"] in ("resolve", "renew")), None)
    view["renewal_required"] = bool(renewal_enabled(state) and last and last.get("basis") != basis(view))
    view["renewal_enabled"] = renewal_enabled(state)
    return dict(view, revision=digest(encode([state["token"], view])))


def pending_renewal(state, current):
    return renewal_enabled(state) and any(
        (current if key == current["id"] else review(state, key))["renewal_required"]
        for key in state["choices"])


def complete(view):
    return (all(view["current"].values())
            and all(view["current"][p] == sha for p, sha in view["evidence"].items())
            and view["product"]["finding"] in ("unconfigured", "pass"))


def journal(state):
    lines = ["# Decision journal", ""]
    for i, event in enumerate(state["events"], 1):
        lines.append(f"## {i}. {event['action']} · {event['id']}")
        lines.append("")
        for k, v in event.items():
            if k not in ("id", "action"):
                lines.append("    " + k + " = " + json.dumps(v, ensure_ascii=False))
        lines.append("")
    return "\n".join(lines)


def decide(state, a):
    choices, events = state["choices"], state["events"]
    require(identifier(a.id), "Use a lowercase Core identifier.")
    op = a.op if a.cmd == "decision" else "evidence"
    event = dict(id=a.id, action=op)
    if op in ("add", "revise"):
        require(prose(a.choice) and prose(a.reason) and a.choice.strip() and a.reason.strip(),
                "Provide a choice and reason of 1–512 characters each.")
        event.update(choice=a.choice, reason=a.reason)
    if op == "add":
        require(a.id not in choices, "Already exists. Use decision revise.")
        require(observe(a.principle) is not None, "Provide an existing principle.")
        event.update(principle=a.principle)
        choices[a.id] = dict(principle=a.principle, evidence={}, holds=[], standing="open")
    require(a.id in choices, "Unknown decision. Run decision list.")
    d = choices[a.id]
    if op == "show":
        return review(state, a.id)
    if op in ("add", "revise"):
        d.update(choice=a.choice, reason=a.reason, standing="open")
    elif op == "evidence":
        checksum = file_hash(a.file)
        require(checksum, "Missing evidence file.")
        d["evidence"][a.file] = checksum
        event.update(file=a.file, sha256=checksum)
    elif op == "challenge":
        require(a.objection.strip(), "Describe the objection.")
        d["holds"].append(a.objection)
        d["standing"] = "open"
        event.update(objection=a.objection)
    elif op in ("resolve", "renew", "commit"):
        current = review(state, a.id)
        require(current["revision"] == a.at, "Stale review. Inspect decision show again.")
        event.update(review=current["revision"], files=current["current"], product=current["product"])
        if op in ("resolve", "renew"):
            require(a.disposition.strip(), "Describe the independent disposition.")
            if op == "resolve":
                require(d["holds"], "Need active objections.")
            else:
                require(not d["holds"] and current["renewal_required"], "No pending renewal or unresolved objections.")
            if renewal_enabled(state):
                require(complete(current), "Restore the principle, evidence and product check before independent review.")
            if complete(current):
                event["basis"] = basis(current)
            event.update(disposition=a.disposition, resolved=list(d["holds"]))
            d["holds"].clear()
        else:
            require(current.get("source_current", True), "Restore the proposal and confirmed parent or make a new draft.")
            require(not held(state) and d["standing"] == "open", "Held or already decided.")
            require(not pending_renewal(state, current), "Changed basis. Inspect status and record independent renewal.")
            require(all(current["current"].values()) and all(current["current"][p] == sha
                    for p, sha in d["evidence"].items()), "Missing or changed evidence. Review and attach again.")
            require(current["product"]["finding"] in ("unconfigured", "pass"), "Resolve the product finding first.")
            d.update(standing="decided")
            event.update(choice=d["choice"], reason=d["reason"])
    state.pop("turn", None)
    events.append(event)
    save(state)
    return review(state, a.id)


def disclose(state, a, received=None):
    # Each authorization is an operator assertion for these exact bytes, used once.
    if a.cmd == "export":
        require(a.purpose.strip(), "Describe the disclosure purpose.")
        d = state["choices"].get(a.id)
        require(d and not held(state) and d["standing"] == "decided", "Withheld.")
        current = review(state, a.id)
        require(current.get("source_current", True), "Withheld. Check the proposal and parent.")
        if renewal_enabled(state):
            require(not pending_renewal(state, current), "Withheld pending renewed review.")
        scope = digest(encode([state["token"], a.id, a.audience, a.purpose]))
        issued = state["outgoing"].get(state["name"] + "/" + scope, {}).get("items", {})
        parents = {x["parent"] for x in issued.values()}
        parent = next((i for i in issued if i not in parents), None)
        entry = dict(kind="decision", origin="human", text=d["choice"], basis=d["reason"])
        view = dict(limit="partial", entries=[entry])
        if a.snapshot is not None:
            require(a.snapshot in issued, "Unknown snapshot for this release.")
            snapshot = issued[a.snapshot]
        elif parent and issued[parent]["view"] == view:
            snapshot = issued[parent]
        else:
            snapshot = dict(v="0.4", type="snapshot", id=str(len(issued)+1), parent=parent,
                            audience=a.audience, purpose=a.purpose, source=state["name"],
                            scope=scope, standing="decided", view=view)
        data = encode(snapshot)
        require(decode(data)[0] == "ok", "Check audience ID and purpose length.")
        if a.authorize is None:
            return dict(preview=snapshot, authorize=digest(data))
    else:
        data = received if received is not None else observe(a.file)
        require(data is not None, "Missing snapshot.")
        status, snapshot = decode(data)
        require(status == "ok", status)
        require(snapshot["source"] == a.source and snapshot["audience"] == state["name"]
                and snapshot["purpose"] == a.purpose, "Withheld.")
        lineage = a.source + "/" + snapshot["scope"]
        if a.cmd == "withdraw":
            retained = state["incoming"].get(lineage, {}).get("items", {})
            require(digest(data) == a.sha256 and retained.get(snapshot["id"]) == snapshot,
                    "Identify a previously received record.")
            state.setdefault("withdrawn", {})[lineage] = True
            save(state)
            return dict(status="withdrawn")
        require(lineage not in state.get("withdrawn", {}), "Withheld.")
    require(digest(data) == a.authorize, "Withheld. Verify exact bytes and current authorization.")
    facts = dict(sourceBound=True, permission=True, withdrawn=False, derivativesCleared=True,
                 audience=True, purpose=True, safeStanding=True, localStanding=True)
    writing = a.cmd == "export"
    status, display = exchange(state["outgoing" if writing else "incoming"], a.cmd,
                               snapshot if a.cmd == "read" else data,
                               a.audience if writing else state["name"], a.purpose, facts)
    if a.cmd != "read":
        save(state)  # includes quarantine
    if a.cmd == "read":
        require(display == snapshot, "Withheld.")
    if status == "exported":
        return data
    require(status in ("historical", "duplicate"), status)
    return dict(status=status, **({"display": display} if display else {}))


def run(a):
    if a.cmd == "workspace":
        from .workspace import serve
        return serve(a)
    if a.cmd == "ui":
        from .ui import serve
        return serve(a)
    if a.cmd == "init":
        from .starter import start
        return start(a)
    if a.cmd == "create":
        require(identifier(a.name), "Use a lowercase project identifier.")
        return dict(status=initialize(a.name, {}))
    if a.cmd == "validate":
        return dict(status=decode(observe(a.file) or b"")[0])
    if a.cmd == "advise":
        from .advice import turn
        return turn(a, held, review)
    with locked() as state:
        if a.cmd == "dgf":
            from . import dgf
            return dgf.run(state, a, review)
        if a.cmd == "adviser":
            from .advice import manage
            return manage(state, a)
        if a.cmd == "review-policy":
            if a.require_renewal and not renewal_enabled(state):
                # Previous applications must refuse the new policy instead of bypassing it.
                state["version"] = 4 if state["version"] == 3 else 2
                state.pop("turn", None)
                state["events"].append(dict(id=state["name"], action="require-renewal"))
                save(state)
            return dict(require_renewal=renewal_enabled(state))
        if a.cmd == "doctor":
            return dict(status="ready", project=state["name"], custody=str(location()))
        if a.cmd == "status" or (a.cmd == "decision" and a.op == "list"):
            return dict(project=state["name"], product=product(state),
                        documents=list(dict.fromkeys(documents(state))),
                        decisions={i: dict(standing=d["standing"], holds=len(d["holds"]),
                                           **({"renewal_required": review(state, i)["renewal_required"]}
                                              if renewal_enabled(state) else {}))
                                   for i, d in state["choices"].items()})
        if a.cmd == "history":
            return journal(state) if a.markdown else state["events"]
        if a.cmd == "check":
            if a.set:
                require(independent(a.set[0], documents(state)),
                        "Use an independent observation outside governance documents.")
                state.pop("turn", None)
                state["rule"] = a.set
                save(state)
            return product(state)
        if a.cmd in ("export", "import", "read", "withdraw"):
            return disclose(state, a)
        return decide(state, a)


def main():
    os.umask(0o077)
    if sys.argv[1:2] == ["agents"]:
        from . import agents
        return agents.main(sys.argv[2:])
    a = commands().parse_args()
    try:
        result = run(a)
        if result is None:
            return
        if isinstance(result, bytes):
            try:
                sys.stdout.buffer.write(result)
                sys.stdout.buffer.flush()
            except OSError:
                # Do not let interpreter shutdown retry an uncertain disclosure.
                with open(os.devnull, "wb") as sink:
                    os.dup2(sink.fileno(), sys.stdout.fileno())
                print("ODGI: Delivery uncertain. Verify receipt before reissuing.", file=sys.stderr)
                sys.exit(6)
        elif not a.json and (a.cmd == "status" or (a.cmd == "decision" and a.op == "list")):
            print("Project", result["project"])
            print("Product check", result["product"]["finding"])
            for key, item in result["decisions"].items():
                print(key, item["standing"], "·", item["holds"], "unresolved objections",
                      "· renew review" if item.get("renewal_required") else "")
            if any(item["holds"] for item in result["decisions"].values()):
                print("Project on hold. Inspect with odgi decision show ID.")
            elif not result["decisions"]:
                print("No decisions yet. Try odgi decision add --help.")
            for path in result["documents"]:
                print("Document", path)
        elif isinstance(result, str):
            print(result)
        else:
            print(json.dumps(result, indent=None if a.json else 2, ensure_ascii=a.cmd in ("advise", "adviser", "read", "import")))
        if a.cmd == "check":
            sys.exit({"pass": 0, "fail": 4}.get(result["finding"], 5))
        if a.cmd == "validate" and result["status"] != "ok":
            sys.exit(3)
    except Refusal as exc:
        print("ODGI:", exc, file=sys.stderr)
        sys.exit(3)
    except (OSError, ValueError, KeyError, RuntimeError, TypeError):
        print("ODGI: Check paths, permissions and custody. Inspect status before retrying.", file=sys.stderr)
        sys.exit(6)
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)
