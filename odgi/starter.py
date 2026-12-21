"""Inspect and apply a human's optional document plan without executing project code."""
import json
from pathlib import Path
import sys
import unicodedata

from .exchange import identifier
from .store import (MARKER, RECOVER, atomic, independent, initialize, load, local, location, observe,
                    owned, require, verify_marker)

DEFAULTS = {
    "Purpose": ("governance/Purpose.md", "Who will this serve?"),
    "Principles": ("governance/Principles.md", "Which promise should survive a change?"),
    "Interaction": ("governance/Interaction.md", "How can someone undo a choice?"),
    "Contract": ("governance/Contract.md", "Describe a behavior, its exceptions and a test."),
    "Responsibilities": ("governance/People.md", "Who decides and who can review independently?"),
    "Objections": ("governance/Review.md", "How can a person pause a change and appeal safely?"),
    "Evidence": ("evidence/README.md", "Where do observations live and who may see them?"),
    "Advice": ("governance/Advice.md", "Off by default. Describe any acceptable advisers here."),
}


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "Duplicate configuration key.")
    return result


def prompt(label):
    print(label, file=sys.stderr, end="", flush=True)
    return input()


def guided():
    name = prompt("Project ID (lowercase, no spaces) > ")
    docs = {}
    for title, (default, question) in DEFAULTS.items():
        path = prompt(f"{title} file [{default}] or - to skip > ") or default
        if path == "-":
            continue
        require(path not in docs, "Choose different file names.")
        if local(path).is_file():
            docs[path] = None
        else:
            text = prompt(question + " [keep prompt] > ") or question
            docs[path] = f"# {title}\n\n{text}\n"
    file = prompt("Optional product result file [skip] > ")
    return dict(name=name, documents=docs, check=[file, prompt("Expected text > ")] if file else None)


def paths(plan, ready=False):
    seen = set()
    if plan.get("check"):
        seen.add(unicodedata.normalize("NFC", str(local(plan["check"][0]))).casefold())
    for name, body in plan["documents"].items():
        file = local(name)
        require(body is None or isinstance(body, str), "Use document text or null for an existing file.")
        if body is not None:
            body.encode("utf-8")
        name.encode("utf-8")
        key = unicodedata.normalize("NFC", str(file)).casefold()
        require(not any(key == k or key.startswith(k+"/") or k.startswith(key+"/") for k in seen),
                "Document paths overlap.")
        seen.add(key)
        require(all(not p.exists() or p.is_dir() for p in file.parents), "Blocked parent directory.")
        require(file.is_file() if file.exists() else ready or body is not None, "Missing mapped file or occupied path.")
        yield name, file, body


def preview(plan):
    require(isinstance(plan, dict) and set(plan) <= {"name", "documents", "check"}
            and identifier(plan.get("name")) and isinstance(plan.get("documents"), dict),
            "Expected name, documents and optional check. See STARTER.md.")
    rule = plan.get("check")
    if rule is not None:
        require(isinstance(rule, list) and len(rule) == 2 and all(isinstance(x, str) for x in rule),
                "Use [file, expected text] for check.")
        require(independent(rule[0], plan["documents"]), "Choose a separate product observation.")
        rule[1].encode("utf-8")
    path = location()
    if path.parent.exists():
        owned(path.parent, True)
    status = "new"
    if path.exists():
        state = load()
        require(plan == state["plan"], "Conflicting configuration. Keep original settings.")
        status = "unchanged" if state["ready"] else "resume"
        if state["ready"]:
            rule = state["rule"]
        if state["ready"] or MARKER.exists():
            verify_marker(state)
    else:
        require(not MARKER.parent.exists() and not MARKER.parent.is_symlink(), RECOVER)
    changes = {}
    for name, file, body in paths(plan, status == "unchanged"):
        if file.exists():
            changes[name] = "map existing, preserve contents"
        elif status == "unchanged":
            changes[name] = "missing, leave deleted"
        else:
            changes[name] = {"create": body}
    root = Path.cwd()
    git = next((str(p) for p in (root, *root.parents) if (p / ".git").exists()), None)
    return dict(root=str(root), git=git, project=plan["name"], action=status, documents=changes,
                marker=str(MARKER), private=str(path), check=rule, advice="no configuration changes")


def apply(state):
    plan = state["plan"]
    for name, file, body in paths(plan):
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            atomic(file, body.encode("utf-8"))
    state["rule"] = plan.get("check")


def start(args):
    if args.config:
        if args.config == "-":
            require(args.yes or args.dry_run, "Stdin requires --dry-run or --yes.")
            data = sys.stdin.buffer.read()
        else:
            data = observe(args.config)
        require(data is not None, "Missing setup configuration.")
        plan = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    elif args.name:
        docs = {path: f"# {title}\n\n{question}\n" for title, (path, question) in DEFAULTS.items()}
        plan = dict(name=args.name, documents=docs)
    else:
        require(not args.yes, "Supply --name or --config with --yes.")
        path = location()
        if path.parent.exists():
            owned(path.parent, True)
        plan = load()["plan"] if path.exists() else guided()
    report = preview(plan)
    if args.dry_run:
        return report
    print(json.dumps(report, indent=2), file=sys.stderr)
    if not args.yes and prompt("Apply this plan? Type yes to proceed > ") != "yes":
        return dict(status="cancelled")
    return dict(status=initialize(plan["name"], plan, apply, lambda: preview(plan) == report))
