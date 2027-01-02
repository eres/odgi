"""Opt-in Design Memory for the ODGI Workspace source checkout."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

from odgi import agents
from odgi.memory import Memory, records
from odgi.store import atomic, encode, owned, require

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "maintainers/design/memory-sources.json"
PRODUCT = "odgi-workspace-development"
SOURCES = {
    "maintainers/design/continuity.md",
    "maintainers/design/adaptive-interaction.md",
    "maintainers/design/routing-review.md",
    "maintainers/design/intelligence-selection.md",
    "docs/practice/workspace-design.md",
    "docs/practice/base-dgf.md",
}
HUMAN = {"agreed-principles", "human-direction"}
ON_DEMAND = {"experience-access-observation", "experience-access-lesson",
             "service-connection-observation", "service-connection-lesson"}
RESUME = (
    "pending-question", "workspace-scope", "workspace-principles", "dgf-scopes",
    "workspace-composition", "composition-rationale", "navigation-tree", "personalization-open",
    "trial-hypotheses", "composition-outcome", "first-evaluation", "human-decisions-open",
)


def private_path(value):
    path = Path(value)
    require(path.is_absolute() and path.resolve() == path and ROOT not in (path, *path.parents)
            and not any(os.path.lexists(p / ".git") for p in (path, *path.parents)),
            "Choose an absolute, resolved path outside Git checkouts.")
    return path


def profile(folder):
    return dict(active=PRODUCT, products={PRODUCT: str(folder / "memory.sqlite")}, permissions=["read"])


def register(folder):
    folder = private_path(folder)
    folder.mkdir(mode=0o700)
    atomic(folder / "profile.json", encode(profile(folder)), mode=0o600)
    return folder / "profile.json"


def sources():
    require(MANIFEST.resolve() == MANIFEST and MANIFEST.is_file(), "Source manifest unavailable.")
    entries = agents.decode(MANIFEST.read_bytes())
    require(isinstance(entries, list) and len(entries) <= 32, "Check the source manifest.")
    specs, seen = [], set()
    for entry in entries:
        spec = dict(entry)
        label, key = spec["source"], spec["id"]
        require(label in SOURCES and key not in seen and len(spec["excerpt"]) == 2
                and "path" not in spec and "history" not in spec and spec.get("scope", "product") == "product",
                "Check the authorized source, excerpt and identifier.")
        require(spec["status"] not in HUMAN or "reviewed" in spec, "Human direction needs a reviewed excerpt.")
        seen.add(key)
        specs.append(dict(spec, path=ROOT / label))
    return specs


def expected(specs):
    rows, _ = records(PRODUCT, specs, native=False)
    require(sum(len(encode(row)) for row in rows.values()) <= 65536, "Shorten the authorized passages.")
    return {key: row for (key, position), row in rows.items() if position == 0}


def indexed(memory):
    rows = memory.search(PRODUCT, history=True, limit=33, max_bytes=65536)
    require(len(rows) <= 32 and all(row["current"] for row in rows), "Unexpected Workspace cache contents.")
    return {row["id"]: row for row in rows}


def coverage(specs, current):
    return sorted({spec["source"] for spec in specs if spec["id"] not in current})


def status(specs, current, cached):
    return dict(changed=sorted(key for key, row in current.items() if cached.get(key) != row),
                removed=sorted(cached.keys() - current.keys()),
                missing_sources=coverage(specs, current))


class WorkspaceService(agents.Service):
    def __init__(self, path):
        path = Path(path)
        folder = private_path(path.parent)
        require(path.name == "profile.json", "Use the Workspace profile.")
        super().__init__(path)
        require(self.config == profile(folder), "Use a dedicated read-only Workspace profile.")
        self.tools["resume"] = dict(
            name="resume", description="Recover the current Workspace design question and its curated context.",
            inputSchema=agents.schema(), annotations=dict(readOnlyHint=True),
        )

    def read_snapshot(self, memory, product, name, args, folder, metadata):
        specs = sources()
        current = expected(specs)
        cached = indexed(memory)
        require(cached == current, "Workspace index is stale. Inspect status and sync before retrieval.")
        metadata["missing_sources"] = coverage(specs, current)
        if name == "resume":
            refs = ("id", "source", "revision", "status")
            detail = (*refs, "authority", "fields")
            context = dict(
                records=[{field: cached[k][field] for field in detail} for k in RESUME if k in cached],
                missing_context=[k for k in RESUME if k not in cached],
                related=[{field: row[field] for field in refs}
                         for k, row in cached.items() if k not in RESUME and k not in ON_DEMAND],
            )
            require(len(encode(context)) <= 12000, "Resume context is too large. Use exact IDs and shorten passages.")
            return context
        return super().read_snapshot(memory, product, name, args, folder, metadata)


def update(action, config):
    service = WorkspaceService(config)
    path = Path(service.products[PRODUCT])
    if action == "status":
        specs = sources()
        current = expected(specs)
        if not path.exists():
            return dict(index="missing", **status(specs, current, {}))
        with Memory(path, readonly=True) as memory:
            delta = status(specs, current, indexed(memory))
        return dict(index="stale" if delta["changed"] or delta["removed"] else "current", **delta)

    # Serialize our writers so a late refresh cannot reinstall an older snapshot.
    with service.path.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        specs = sources()
        expected(specs)  # Validate before creating a cache.
        with Memory(path) as memory:
            require(not memory.db.execute("SELECT 1 FROM documents WHERE product != ? LIMIT 1",
                                          (PRODUCT,)).fetchone(),
                    "Use a cache dedicated to the Workspace.")
            result = memory.sync(PRODUCT, specs)
            specs = sources()
            current = expected(specs)
            require(current == indexed(memory), "Sources changed during sync. Inspect status and retry.")
        return dict(**result, missing_sources=coverage(specs, current))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init").add_argument("directory", type=Path)
    for op in ("sync", "status"):
        sub.add_parser(op).add_argument("profile", type=Path)
    using = sub.add_parser("agents", help="Use the existing CLI/stdio contract with a freshness check.")
    using.add_argument("options", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        if args.action == "agents":
            return agents.main(args.options, service_factory=WorkspaceService)
        result = (dict(profile=str(register(args.directory))) if args.action == "init"
                  else update(args.action, args.profile))
        print(json.dumps(result))
    except agents.ERRORS as exc:
        sys.exit(f"Workspace continuity unavailable: {exc}")


if __name__ == "__main__":
    main()
