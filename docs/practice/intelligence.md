# Optional analysis of Design Memory

## Boundary audit

The existing [adviser](../../ADVISERS.md) accepts a short question. It checks one
project provider, decision revision, holds, a five-minute preview and a single
release. It records possible exposure in private custody. A text answer carries
no authority. The adapter neither searches Memory nor distinguishes a guess
from an observation.

The Python service in `odgi.intelligence` takes selected snapshots directly.
It shares destination validation, the direct HTTP client, environment-only
credentials, bounded reply checks and the Ollama and compatible chat codecs.
It leaves the project provider and turn untouched. It keeps no durable exposure
log. Treat every attempted send as possible disclosure, including after a crash.
There is no retry or fallback. No change to Core 0.4 or the eight collections.

## Use from a trusted host

Run from a trusted source distribution with Python 3.9+. Use
[Memory](memory.md) to retrieve rows for one authorized product. Review source
revisions, rights, holds, counterevidence and missing material first. With no
model, `Studio().prepare(product, question, rows)` returns the selected facts
and evidence references with empty analysis. The question may stand alone.

```python
from odgi.intelligence import Model, Studio

local = Model("ollama", "http://127.0.0.1:11434/api/generate", "YOUR_MODEL",
              direct=True, timeout=60, max_bytes=16384, max_tokens=1024)
studio = Studio(primary=local)
preview = studio.prepare(product, question, rows)
# Display destination, policy and the complete request as escaped plain text.
# Let the person decline with studio.cancel() or enter the displayed code.
```

Only after explicit permission for this disclosure and confirmation of audience,
non-retention, model, costs and credentials, call
`studio.send(preview, authorize=entered_code, cleared=True)`. Each studio has
one live preview for five minutes. Preparing another invalidates the last.
Cancel before the request write to stop it. Cancellation can wait for a write
and discard a late reply. It cannot recall a disclosure. This is a trusted
in-process interaction, with no human identity verification. Never expose
the release operation to a model.

- A second opinion requires configuring `Studio(primary=local, second=other)`
  and separately preparing with `opinion="second"`. No previous reply is
  forwarded. For example, a compatible endpoint could use
  `Model("compatible", "https://example.invalid/v1/chat/completions", "MODEL", policy="external", use_key=True)`.
  Use only a trusted HTTPS service. Set `ODGI_ADVISER_KEY` privately for
  that endpoint alone. Do not embed secrets in URLs, model names, inputs,
  diagnostics, exports or documents. The known key is screened for direct
  echoes. Other secrets and disguised leaks require human review.
- Default policy permits only literal 127.0.0.1. Verify the daemon, installed
  weights, logging and downstream forwarding. The host must guard every
  project, including standalone Markdown. Native rows additionally require
  running in the matching project root without holds at preview, setup,
  write and return. Snapshot comparisons intentionally permit earlier
  revisions. Refresh Memory for current status. No live file freshness check
  or discovery runs during analysis.
- The application body includes the instructions, question and selected
  fields with IDs, revisions and context labels. Source and evidence metadata
  stay local unless repeated in the selected text or labels. The whole preview
  contains private information. Do not log it. The input budget counts UTF-8
  prompt bytes, up to 50 records. Generation limits are provider requests per
  send. Verify tokenization, truncation, total spend and retention separately.
  Socket timeouts are per operation. Unsupported options or malformed analysis
  require a new review.
- Facts describe what the selected records say. Evidence lists their references.
  The model can supply only `untrusted_analysis` with `inferences`, `hypotheses`,
  `recommendations`, `open_questions` and `learning`. Verify free-text citations
  and meaning against the retained records. Display strings inertly. One
  candidate lesson may link an unambiguous memory ID and its pinned revision.
  Inspect its conditions, limits, counterevidence and next test. A human can
  separately use the [Base DGF](base-dgf.md) workflow. No output changes a
  record, settles an objection or approves a rule.

## ODGI product review · pending

**Question.** How can a designer explore competing readings without losing
the original account? P02 protects initiative, P03 connects evidence and
P05 protects attention. Considered automatic summarization and a single
question-only adviser. Propose deliberate selection and an optional second
reading with the same inspection step. This costs time and reduces accidental
disclosure opportunities. Objection remains that fluent suggestions may
anchor judgment or fabricate citations.

**Evidence.** `python3 -B test_intelligence.py -v` exercises simulated sends,
changed previews, cross-product refusal, cancellation, holds and attempted
promotion of model output. This tests the interaction contract. Designer
comprehension remains unobserved. ERES decides how to present disagreements
and when an invitation is appropriate. Candidate learning for a future
Memory case: separate readings may help reviewers notice gaps when comparing
short records. Long cases may overload them. Compare against unaided review,
including whether people catch a false citation. No approved UX follows.

For local Ollama the request supplies a [structured output schema](https://docs.ollama.com/capabilities/structured-outputs)
and temperature zero. Validation still applies to the reply. Unsupported settings
can fail. No automatic downgrade occurs.

Changes to a native project's custody marker invalidate native analysis even
when its directory and name stay unchanged. Re-index the intended project in
a fresh private cache after reinitialization and inspect a new preview.
Standalone Markdown remains subject to host authorization.
