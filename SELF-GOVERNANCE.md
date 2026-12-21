# Can the workspace govern its own design?

A proposed method is to record a design choice before implementing it, test a
reversible version and attach the result without confirming the choice. The
following fictional exercise can be repeated with the public distribution.
It examines product behavior and the ability to object separately.

## An example to try

A lettering workshop wants to let someone sketch privately before inviting
criticism. Start a new project. Write this original fictional principle in
governance/Principles.md and register the proposal.

```sh
odgi decision add sketch governance/Principles.md "Keep the first sketch private" "A shared canvas could expose unfinished work. Compare it with an optional invitation."
odgi ui
```

| Need and proposal | Counterexample | Observation to attach |
|---|---|---|
| Express a first idea without a suggestion | A model is contacted as soon as writing starts | Inspect the request log while creating a proposal with advice off |
| Distinguish review from consent | A passing product check clears an objection | Raise a concern, restart, try confirmation through both surfaces |
| Preserve a writer's work | Saving an old draft erases an external edit | Change the file separately and check both the refusal and the retained draft |
| Retain local authority | Reading another studio's history creates a local decision | Verify the empty local list, withdraw and repeat the read |

After actually testing, record method, result, date and limits in a local file.
Use Attach evidence and inspect the fingerprint. Change the proposal if the
result challenges it. Leave genuine decisions open until review by authorized
people. For a fully automated rendition, use [the browser script](check-ui.cjs).
It supplies fictional reviews and consent only in disposable projects.

## What the automated exercise showed

On 2026-12-21 Chromium 151 ran a fresh setup and mapped an existing Git folder
without changing its Markdown. From a chosen folder the fresh path took two
text entries, preview, acknowledgment and apply. The mapped path used an ID,
template toggle, one path, preview, acknowledgment and apply. A new idea with
the default principle used two button activations and three entries. Opening a
listed decision, raising an objection, entering the concern and submitting took
four actions. These counts describe one script and exclude reading and typing effort.

The same choice appeared through both interfaces. After restart, the UI showed a
pause and CLI confirmation failed. A changed attachment was visible independently
of the hold. A stale editor refused a save and kept the draft. The recipient
could read authorized history, acquired no decision and lost subsequent access
after withdrawal. A scripted adviser had no effect on standing. A separate
loopback test cancelled an outstanding CLI request from the UI endpoint.

Plain [Markdown and Git](EVALUATION.md) also recovered reasons and objections
with fewer specialized commands. The independent observation caught the same
byte mismatches. ODGI adds an enforced pause within its own workflow and a
narrower transfer. It adds custody, identifiers and explicit permissions to
understand. A project-wide pause protects against renamed choices but also
delays unrelated work. A full journal is easier to read without ODGI than a
scoped snapshot, and exposes more information.

## Visual and accessibility review

| State | Desktop | Mobile |
|---|---|---|
| Overview | [1440 px](screenshots/overview-1440.png) | [390 px](screenshots/overview-390.png) |
| Objection | [1280 px](screenshots/objection-1280.png) | [390 px](screenshots/objection-390.png) |
| Disclosure | [1280 px](screenshots/disclosure-1280.png) | [390 px](screenshots/disclosure-390.png) |

The script checked horizontal fit at 390, 768, 1280 and 1440 px, skip navigation,
keyboard entry, Escape, focus return and reload. Narrow layouts stack content
and use Menu. The interface has named native controls, textual findings, visible
focus, a status region and reduced motion styling. Inspection found the mobile
JSON preview pushed consent below the first screen. A readable summary now
precedes expandable exact fields. Paused decisions show Review pause.
Retesting also covered stale saves and a new acknowledgment for withdrawal.

These are engineering observations. WCAG 2.2 AA remains a target. Spoken
output, zoom, alternative input, comprehension of disposition, scope, custody
and SHA-256, and whether designers feel able to dissent need human evaluation.
No participant results, external adoption or independent implementation are
claimed. The interface remains a proposal for the project owner.
