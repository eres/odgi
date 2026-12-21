# Local project architecture

The installed application is an isolated Python zipapp. It contains no test driver.
The product conventions below are separate from normative Core v0.4.

| Boundary | Data and control |
|---|---|
| [Starter](odgi/starter.py) | Read an explicit plan, preview, confirm, recheck and create missing files only. No Git operations. |
| [Custody](odgi/store.py) | Bind a public marker and owned folder identity to a private per-path state file. Serialize cooperating processes with flock on a stable sibling. Checksum and replace atomically. |
| [Project](odgi/project.py) | One account records independent human review externally verified by the operator. Events and current choices persist together. Any hold blocks every local commitment, export and adviser turn. Check sampled product bytes independently. |
| [Optional advice](odgi/advice.py) | Preview one question. Consume once, connect, recheck, persist uncertainty, POST, await unlocked, verify again and display inert text. |
| [History](odgi/exchange.py) | Decode only snapshots. Keep producer allocations and incoming lineages apart from local choices. Authorize the exact bytes at each presentation. |

The fixed layout is only a marker. No project script, model response, imported
snapshot or editable role list is executed. Journal export is an explicit private
copy. An operator with account access can override local controls. No external
enforcement or distributed consensus is provided. See [trust and recovery](CLI.md).

## How Bicycle works

A visitor reserves seeds. A designer chooses how reservation should work. These are different decisions. The first belongs to the fictional product. The second is the choice protected by Core.

| Boundary | Implementation | What crosses it |
| --- | --- | --- |
| Product | [quality.py](quality.py) | The inventory records the request and observed stock. A separate check compares events with the one-request rule. A missing observation can leave the result indeterminate. |
| Person and adviser | [seed.py](seed.py), [host.py](host.py) | The simulator supplies fictional identities, trusted facts and a clock separately from the message. The host orders operations, checks authority and revision, and records only accepted effects. Only release sends the approved view. Advice is text. |
| History | [producer.py](producer.py), [reader.py](reader.py) | The producer checks a narrowed snapshot. Each receiver checks current permissions and its own chain of records. A read repeats those checks. There is no path from the reader to a command. |
| Wire | [wire.py](wire.py), [wire schema](protocol/odgi-0.4.schema.json) | Validate raw UTF-8 and JSON tokens before version and closed shape. The fixed decoder handles the keywords used here. Schema identifiers resolve locally. |
| Test | [conformance.py](conformance.py), [cli.py](cli.py) | A fresh subprocess receives each case through a trusted test interface. The parent compares observed results with pinned [vectors](protocol/odgi-0.4.vectors.json) in the [fixture format](protocol/odgi-0.4.fixtures.schema.json). |

## Follow a turn

Run `python3 -B conformance.py --trace release-first --verbose`. Routing selects the kind of work. A grant prepares a question. Release discloses it. Pausing after release closes the turn, so a later answer is refused while past disclosure stays visible. Compare `pause-first`. A human can also record a decision without asking for advice. The host models recovery with a surviving in-memory supervisor, and never automatically repeats an uncertain send.

To implement a subset, start with [Core v0.4](protocol/ODGI-CORE-v0.4.md), the two schemas and the vectors. Write down expected refusals before running the [driver](DRIVER.md). Identify the operations and directions you actually implement. Report discrepancies separately from implementation changes. A test harness can inject permissions and see state that a wire peer must never control or receive.

## Two browser experiences

**Guided replay.** [tour.py](tour.py) runs each path from scratch, includes its action log, and renders [Bicycle.html](Bicycle.html) with inline CSS and the packet drawing from the exercise. Ordinary fragment links choose scenes. The page has no script, input form, service, external assets or shared state. Run `python3 -B tour.py > replay.html` to regenerate a comparison copy. The regression suite compares the packaged page with a fresh rendering.

**Full exercise.** [demo.py](demo.py) serves fixed assets and a single in-memory library on 127.0.0.1. Browser actions use the same simulator as the terminal. The server checks host and the origin of changes. Anyone with local access could affect this exercise. Use one tab on a trusted machine with fictional data. Never expose this process or the privileged driver as a public service.

**Hosting boundary.** The [Bicycle website](https://eres.github.io/odgi/) serves only the guided replay and static reading pages. GitHub Pages logs visitor IP addresses for security. The source and distribution are available from the [release repository](https://github.com/eres/odgi).

## Installed local workspace

`odgi ui` lazily starts [a threaded loopback server](odgi/ui.py) in the chosen
project root. The [browser client](odgi/web/app.js) sends named operations.
No subprocess command strings or arbitrary project assets are served. Public
GETs contain only three static assets. POST requires exact Host, same Origin,
JSON and a random per-process session value. The private fragment moves into
tab session storage. Requests carry a custom header. Responses prohibit
caching, embedding and external resources. Trust the local browser and account.

The adapter checks affirmative human declarations that argparse normally
requires. It reuses Starter preview and initialization, project locks, review,
decision, check, journal and disclosure operations. Additional Markdown mappings
live beside the original setup plan. Saves check the observed digest. The UI
uses the same optional renewed-review policy as the CLI. The installed CLI
remains usable without a browser. Version 2 custody is opt-in and older clients
refuse it. Core v0.4 and Bicycle are unchanged.

The advice presenter writes inert JSON inside the final admission lock.
While waiting for a provider the lock is released for cancellation. The client
also discards responses superseded by a local cancellation. Only the scripted
adapter and the literal local Ollama endpoint are selectable here. CLI-only
provider settings cannot trigger an external request through the UI. Incoming
history stays out of project views. A fresh authorized operation handles each
selected file. The visible scope excludes identities, automatic withdrawal
propagation, file watching across a whole repository and collaborative editing.
