# Workspace design continuity

Last reviewed 2026-12-30 against [main at 23e0548](https://github.com/eres/odgi/commit/23e0548f9bada273bd9005414ed01e8c67d55bdd). Scope: the ODGI workspace as a product.

## Resume here

The next question is how a designer can inspect two revisions at reading size, annotate one and return to an unfinished thought. Start with the [adaptive interaction draft](adaptive-interaction.md#first-evaluation). Keep the project and the question constant across alternatives. The first screen, proportions and automatic panel behavior remain open. Do not restart principle discovery to answer a layout question.

## What governs this work

- [Workspace design scope](../../docs/practice/workspace-design.md) records the five principles agreed on December 28. P01 prioritizes design work, P02 protects initiative and authority, P03 connects intuition to evidence, P04 allows revision and P05 protects creative space. Consult the full text and minimum acceptance before proposing a change.
- [Base DGF](../../docs/practice/base-dgf.md) supplies a method and eight initially empty collections. The workspace needs a usable default even when all eight are empty. Its own design criteria govern this product alone.
- Individuals and studios can maintain shared criteria in a Global DGF. Each Product DGF owns its local decisions and outcomes. Review any adoption by scope and revision under [authority and scope](../../docs/practice/authority-and-scope.md). Changing the workspace layout has no effect on those decisions.

## Design Memory · workspace composition · 2026-12-30

**Question.** How can someone move between thinking about a problem and inspecting the work without rebuilding context?

**Alternatives considered.** Editorial reading protects concentration. Guided conversation supports questioning. A split view keeps the artifact and discussion visible together. A fixed split can leave too little room to inspect a design. Switching between separate experiences risks losing the thread.

**Human direction.** Use one workspace with three functions: Navigation, Conversation and Activity. Start exploration with project navigation on the left, conversation central and a narrower contextual Activity area on the right. Give the artifact more room during review. Let people change the arrangement and ordering to fit their practice. Preserve a useful default for someone who never customizes anything.

**Rationale.** The object of attention changes during work. A designer may start with a question or an artifact. They should be able to return to either without repeating the question, losing a draft or tending a permanent queue. Advice remains optional.

**Outcome.** Unknown. This records direction from design review. The proposed controls, triggers, defaults and layouts still need observation. No implementation or user validation is implied.

## What exists

| Evidence | Boundary |
| --- | --- |
| [Foundation and Base DGF](https://github.com/eres/odgi/pull/7), [authority](https://github.com/eres/odgi/pull/8), [workspace scope](https://github.com/eres/odgi/pull/9) | Foundation, Discovery and Inheritance reflect starting conditions. Evaluation can run throughout. |
| [Interaction services](../../docs/practice/interaction.md) | Identity, appearance, project-bound drafts and local dictation exist. Switching projects uses separate sessions. A display name grants no access. |
| [Memory](../../docs/practice/memory.md), [analysis](../../docs/practice/intelligence.md), [agents](../../docs/practice/agents.md) | Retrieval works over selected snapshots. Optional analysis and scoped agent access do not approve decisions or guarantee current evidence. |

## Candidate experiences

The working inventory covers workspace composition, context switching, idea capture, creative dialogue, living artifacts, contextual annotation, comparative review, human decisions, memory recall and continuous learning. These are questions to investigate. They may overlap, split or disappear. Avoid assigning one component to each.

## Keep continuity without transferring private memory

This is a public, curated account of product reasoning. It is ordinary Markdown. It does not create a DGF record, index itself or seed an adopter's project. Keep personal notes, raw interviews, private project evidence and local indexes outside this repository. If a private case informs a public change, publish only the authorized product rationale. Never infer permission from access.

When a decision changes, retain the earlier rationale, identify what superseded it, link the reviewed revision and record dissent or uncertainty. Add observations to the relevant case. A proposed lesson needs a linked memory, limits and a next test. Only a separate human decision changes a rule.

Keep maintainer material outside `docs/practice/` and `SHA256SUMS`. Check [packaging](../../package.py) and [installation](../../install.py) when distribution changes. Anyone with repository access can still read this history.

## Hypotheses for the next trial

Giving the artifact more room during an explicit review may improve reading
and comparison. Returning to the same draft, selected revision and focus may
reduce the effort to resume. Both hypotheses are unvalidated; a dedicated
review surface may outperform an adaptive split at narrow widths.

## Decisions still open

A human still needs to choose the first screen, which temporary transitions
to permit, how preferences apply and persist, which navigation views to offer,
and whether to adopt a tested Experience Pattern. Decide after observing the
comparison, including accessibility, misplaced annotations and draft recovery.
The three-function direction remains in effect. Specific defaults, column
proportions and components await the trial.

## Alternatives set aside for the initial direction

The initial direction uses one adaptable workspace. A permanently fixed split
and switching between separate experiences were considered and set aside as
the starting composition. The fixed split remains a useful comparison baseline
for the trial. This is a description of the recorded direction and trade-offs,
with no claim of a formal rejection or a tested outcome.
