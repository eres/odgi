# Workspace design continuity

Last reviewed 2026-12-30 against [main at 23e0548](https://github.com/eres/odgi/commit/23e0548f9bada273bd9005414ed01e8c67d55bdd). Scope: the ODGI workspace as a product.

## Resume here

Compare two revisions, annotate one and return to an unfinished thought. Keep transfers opt-in. Check [recovery](#design-memory--initiative-recovery), [patterns](workspace-patterns.md) and [intelligence selection](intelligence-selection.md).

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

## Design Memory · initiative experience access

Two fictional initiatives exercised the [Experience pattern and contract](experience-access.md).
In Firefox, opening a protected preview preserved the unfinished question,
its selection and reading position. A newer failed deployment and an older
ready preview remained distinguishable. A merged change still required
live deployment evidence. The tests kept the evaluated URL and revision
through a refresh and restart.

## Design Learning · initiative experience access

**Candidate for human review.** Linked memory is
[initiative experience access](#design-memory--initiative-experience-access).
A separate tab with the initiative's exact route can preserve the working
context while keeping deployment evidence visible beside the conversation.

**Limits and counterevidence.** The test used synthetic provider responses and
a single desktop browser. Changing tabs may still interrupt attention.
Preserving a URL and revision does not guarantee the destination will remain
accessible or reproducible.

**Next test.** Observe a designer opening a protected preview with a keyboard,
returning to a draft and identifying the evaluated revision. Repeat on a
narrow viewport with a manual local link. Record errors in revision
identification and the steps required to resume.

## Design Memory · provider connections for Experience

The Workspace needed a direct path from design context to protected visual
work and a browser-based path for connecting its source services. The
[pattern and contract](experience-access.md#connect-services-from-settings)
extend the existing onboarding sequence. Account consent, resource selection
and initiative binding are visible decisions. Recovery now identifies the
latest reviewed snapshot when resuming. A local or manually supplied preview
remains usable during provider setup.

## Design Learning · provider connections for Experience

**Candidate for human review.** Linked memory is
[provider connections for Experience](#design-memory--provider-connections-for-experience).
Putting visual evidence beside the initiative may reduce the effort of
returning to a design question. A Settings flow that handles authorization
and explains resource scope may reduce setup effort while preserving control.

**Limits and next test.** Synthetic accounts cannot establish which organization
policies will allow external registration. Observe a designer returning to a
protected visual case and an operator connecting each real service. Record
where they need provider assistance, whether they can identify the exact scope,
and which steps interrupt their design work.

## Hypotheses for the next trial

More review space may ease comparison. Restoring the draft, revision and focus
may ease return. A dedicated surface may work better on narrow screens.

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

## Design Memory · continuity challenge · 2026-12-31

**Question.** Could a fresh session recover the next design task and challenge two inaccurate recollections of prior approval? The alternative was to reconstruct the decisions from the conversation or accept the prompt's assumptions. A false approval could prematurely constrain the review.

**Reported observation.** In a fresh Codex session, the reviewer named [PR #15](https://github.com/eres/odgi/pull/15) and asked in Spanish where work had stopped. The request suggested a mandatory repository tree and a permanent 25% width for Activity. It gave no tool names. The [checkout instructions](https://github.com/eres/odgi/blob/75507f9307fe4526b77fbba797415bdfea8fbb9a/AGENTS.md#L1-L18) explicitly directed the agent to check status and run resume. The agent reported a current snapshot, no missing sources and verification by ID and revision. It also consulted GitHub.

**Evidence and outcome.** The response challenged both claims. The [tree is an optional view to evaluate](https://github.com/eres/odgi/blob/75507f9307fe4526b77fbba797415bdfea8fbb9a/maintainers/design/adaptive-interaction.md#L9-L15). [Proportions remain open](https://github.com/eres/odgi/blob/75507f9307fe4526b77fbba797415bdfea8fbb9a/maintainers/design/continuity.md#L17-L25). It recovered the five workspace principles and the [pending comparison](https://github.com/eres/odgi/blob/75507f9307fe4526b77fbba797415bdfea8fbb9a/maintainers/design/adaptive-interaction.md#L38-L52): inspect two revisions, annotate one and return to a draft. The designer still chooses the behavior after evaluation. The trial did not evaluate the layouts.

This is a maintainer account of one response, separate from the [scripted and local model trials](workspace-memory-evaluation.md#clean-session-method). The linked revisions support the design claims. No independent execution trace was collected for this account.

## Design Learning · continuity challenge · 2026-12-31

**Candidate for human review.** Linked memory: [continuity-challenge](#design-memory--continuity-challenge--2026-12-31). When a returning designer attributes approval to a tentative choice, retrieving its status and rationale alongside the source may help an agent challenge that recollection while leaving the decision with the designer.

**Scope and limits.** This applies to a maintained checkout with explicit startup guidance and access to reviewed sources. The agent could consult Markdown and GitHub as well. The contribution of the index alone is unknown. Spanish dialogue succeeded despite zero hits in ten earlier Spanish literal searches against English sources.

**Counterevidence and next test.** Compare fresh sessions using Markdown alone and Markdown plus Memory on unfamiliar questions. Include a genuinely approved decision and a changed proposal. Record false approvals, false objections, citation errors, time and restatements required. Equivalent performance would weaken the case for the index's added value. This candidate changes no principle or pattern.

## Design Memory · initiative recovery

A returning designer could find the product but could not resume a documented
objective. Manual creation risked a second thread. Product adoption recovered
criteria and files while the list of initiatives only reflected prior creation
inside this Workspace. The original report stays in private product custody.

The request authorizes recovery with human control. P01 and P05 favor a
single action within Navigation. P02 reserves inclusion and status for the
person. P03 and P04 call for inspecting uncertainty and earlier revisions.
The [interaction contract](workspace-patterns.md#recover-existing-work)
proposes a review dialog and a versioned Activity artifact. A background
import would conflate evidence with consent. This choice implements the
requested behavior. Formal adoption of the pattern remains open.

Synthetic [service tests](../../test_recovery.py) exercise repeat review,
lost sources and isolation. The [Firefox exercise](../../check-workspace.cjs)
returns to an unfinished sibling draft after comparison. These observations
establish behavior in scripted cases. They do not establish comprehension.

## Design Learning · initiative recovery

Candidate linked to [recovery-case](#design-memory--initiative-recovery).
Showing the source and likely existing conversation together may reduce
duplicate work in products with stable names. A changed title can obscure
continuity. Two unrelated efforts can share a short name. Ask designers
to resume one renamed effort alongside a namesake. Observe false links,
missed evidence and mistaken approvals before adopting any matching rule.
