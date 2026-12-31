# Design Memory · local retrieval

Use this Python service from a trusted host. The product label selects a single snapshot.
Provide separate project IDs and private cache files for separate access grants. Never give
an agent a database containing material outside its clearance. Anyone with filesystem
access can read or change the index. Keep it outside repositories, in a dedicated directory
owned by your account with mode 0700. It contains plain text.

```python
from pathlib import Path
from odgi.memory import Memory

private = Path.home().resolve() / ".gallery-cache"
private.mkdir(mode=0o700, exist_ok=True)
with Memory(private / "memory.sqlite") as index:
    sources = [dict(path=Path("Principles.md"), id="reading", layer="principles",
                    date="2026-12-02", history=[Path("Prior.md")])]
    print(index.sync("gallery", sources))
    print(index.search("gallery", "focus", layer="principles"))
    print(index.search("gallery", id="reading", history=True))
```

## Custody and freshness

- Pass the **complete** authorized list on every sync, including any previous snapshots
  ordered newest first. A plain Markdown path defaults to its stem as ID, product scope,
  memory collection, reference status and unverified authority. Optional `scope`, `status`,
  `authority` and `date` labels come from the caller. They confer no decision power.
  Use distinct IDs. Keep the path mapping privately. Results use basenames and SHA-256
  of exact bytes. Supply approved Git snapshots explicitly. No checkout, discovery,
  credential filtering or automatic access to linked files. Review the entire contents
  before indexing. Use ordinary UTF-8 .md or .markdown files up to 4 MiB each.
- To separate a mixed-status source, give each selected passage its own ID and
  reviewed metadata. Set `excerpt=[start, stop]` to unique literal line prefixes
  in the UTF-8 file. The start is included, and the stop is excluded. Use null
  (Python `None`) to end at EOF. A `source` label can name a stable relative path.
  Results include the passage's inclusive line numbers and the full file's
  SHA-256 revision. An optional `reviewed` SHA-256 of the exact UTF-8 passage
  makes sync refuse an edited passage until it is re-reviewed.
- Set `native=True` only from an authorized ODGI project root with its exact project
  name. A native label remains bound to its original project root in the cache,
  even after a rebuild. Use a fresh cache if the project moves. This additionally reads the locked project decisions, proposal notes, events,
  DGF histories and review flags, including hashes of referenced evidence. It omits
  unsubmitted notebook drafts, including guideline notes withheld from a principle proposal. Inspect the decision via `id="decision:door"`, including
  its journal events, objections and observed digests. DGF records retain revision
  pins, conflicts, links and evidence. Follow `decision` by prefixing `decision:`.
  `dependents` always names current dependents, even on historical results. A shared
  origin retains its global scope and local mode. Check mandates and exceptions
  with the responsible human.
- Serialize writers. Sync before each use. It rereads the inputs and only rewrites
  changed index rows, returning changed and removed IDs and an unchanged count.
  Omission or deletion removes that source on successful sync. An invalid input
  aborts refresh. Stop using old results on failure or revocation. `current` means
  latest supplied revision at sync time. A record can still have review flags.
  Check the canonical revision again before relying on it.
- `rebuild=True` rewrites the selected product. For damage or a tokenizer change,
  close all connections and create a fresh file from authorized inputs. Disposal
  of the cache does not erase backups or guarantee secure deletion of prior pages.
  The sources and project custody remain authoritative.

## Retrieval contract

`Memory(path, readonly=True)` opens an existing file for queries. Search uses literal
whole words, all required, ignoring case and combining accents. It searches IDs,
source labels, fields, decisions, objections and review flags. SQLite FTS5 accelerates
lookups where available at creation. Otherwise the same tokens are scanned in Python.
Results sort by ID, latest first within each ID. Set `history=True` for prior versions.
Filter by exact `id`, `layer`, `scope`, `status`, `source`, `revision`, inclusive `since` and `until` (YYYY-MM-DD),
`conflicts=True` for declared differences or `objections=True` for held decisions.
Undated native records and prior Markdown snapshots are excluded by date filters.
No timestamps are inferred from filesystem metadata. Limit defaults to 50, maximum
1000. Optional `max_bytes` caps total compact ASCII record bytes and fails on excess.

Run `python3 -B test_memory.py --benchmark` for five fictional exact-set checks
and elapsed lookup time. Extend with missed queries and expected IDs before changing
ranking. These checks measure literal retrieval only. They cannot establish semantic
recall, relevance on real products or production throughput.

## ODGI workspace · candidate evaluation

A designer resuming a question needs the earlier alternatives and dissent without
reorganizing files (P01, P03, P05). We considered scanning a repository on demand
and maintaining a second editable record store. An explicit disposable cache limits
discovery and preserves human custody (P02, P04). The fictional garden test follows
a held choice, missing evidence, a superseded case and a dependent lesson. The
refresh tests check product separation, recovery and removal. A person has yet to
test whether revision labels prevent reliance on obsolete results. Alphabetic order
may hide a useful case beyond the result limit. A tentative lesson for small,
explicit collections is to show provenance with the match. A broad query with
many similar results could undermine that approach. Compare time to verify the
right source with and without the revision label. Presentation, retention and any
change to a principle await human review.

## Language boundary and cache upgrade

The same five exact-set cases run with SQLite FTS5 and with a simulated
missing module at table creation. Accent folding lets `indice` match
`índice`. The English term `navigation` matches two benchmark records,
while `navegación` matches neither. Search each source language separately
and compare record IDs. Neither fallback translates or estimates meaning.

Native bindings include the project marker as well as the directory identity.
After upgrading a pre-merge native cache, build a fresh private index from
authorized sources. Preserve the original projects and any pending sessions.
Standalone Markdown snapshots still use the explicit product and source map.
