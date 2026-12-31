# Evaluation of Workspace Design Memory v0.1

## Architecture diagnosis

The baseline is `origin/main` at
`4be0b74029de5de44e9d58d9369fcf127ed2afcf`. Base DGF supplies a local
method with eight empty collections. A Global DGF shares reviewed criteria
and a Product DGF owns its decisions. The criteria for designing the ODGI
Workspace apply to that product. Human review governs revisions to principles
and decisions. [PR #7](https://github.com/eres/odgi/pull/7)
[PR #8](https://github.com/eres/odgi/pull/8)
[PR #9](https://github.com/eres/odgi/pull/9)

Interaction services already preserve product-bound drafts and distinguish
identity from access. Design Memory already offers incremental, revision-linked
offline snapshots. Design Intelligence is optional and uses separate release
authorization. Agent tools already expose profile-scoped queries by CLI and
MCP stdio. [PR #10](https://github.com/eres/odgi/pull/10)
[PR #11](https://github.com/eres/odgi/pull/11)
[PR #12](https://github.com/eres/odgi/pull/12)
[PR #13](https://github.com/eres/odgi/pull/13)

The maintainer notes introduced in PR #14 mix human direction, proposed
behavior and unknown outcomes. A file-level status would conflate them.
A scoped Memory snapshot keeps those passages separable, and verify-on-read
prevents relying on a snapshot after the source or authorization changes.
The Workspace uses its own label and read-only profile. Canonical changes
still go through human review of Markdown. [PR #14](https://github.com/eres/odgi/pull/14)

## Clean-session method

1. Sync the four authorized sources into a new private directory. The first
   sync returned 18 changed IDs. A repeated sync returned 18 unchanged.
2. Run `python3 -B -m maintainers.design.evaluate_memory "$PROFILE"`.
   Each literal query, evidence lookup and source/revision check starts
   a new CLI process. The test also starts a fresh MCP stdio process and
   compares its `resume` response with the CLI response. These checks are
   deterministic.
3. Run `python3 -B -m maintainers.design.evaluate_memory "$PROFILE" --local-agent qwen3.5:9b`
   with the model already installed and served by Ollama on `127.0.0.1`.
   Each trial starts a separate agent process, with an empty message history
   and only the A–J questions plus the tool contract. The prompt alternates
   Spanish and English. The model chose to invoke `resume` once in each trial,
   and the harness independently ran the tool and supplied its result. The
   model had no file tools and both trials used local inference.

The first agent trial conflated Global and Product DGF, gave generic
personalization answers and inferred the tree's status from the open
decision list. We added the DGF boundaries, tree proposal, detailed
personalization questions and outcome record to the startup context, along
with implementation evidence. Repeating the same prompt gave the results
below. The final bundle contains 13 short passages and five references,
and the CLI response was 11,273 bytes.

## Source revisions

| Markdown source | Full-file SHA-256 |
| --- | --- |
| [Workspace scope and principles](../../docs/practice/workspace-design.md) | `2b168f4709af7485d170547d6df88729cc6e2ff727bf347537531b1eec3bafd9` |
| [Base DGF](../../docs/practice/base-dgf.md) | `260041fd7ca677f3547ff1ff55a63a61fc258f711386819c99a10cefdc098129` |
| [Design continuity](continuity.md) | `26706aece9ffa0ac904d85f88f9f2ab8dda9287d604440cfd0c4f887e73050cf` |
| [Adaptive interaction draft](adaptive-interaction.md) | `8ea318749ad5a230c9cf684f5b8aedad4fe7f00d3ba80ca404709b008c6eb889` |

Match the abbreviated digest in the matrix to its source above.
The script emits full exact rows with source path, revision, status and
inclusive line numbers. Repeat `evidence` with the ID and complete revision
or pass `id`, `source` and `revision` together to `search`.

## Ten-question matrix

The English column lists every returned ID for each literal query. The
Spanish column lists the paired literal query. All ten of those returned
zero records against the English corpus. Exact ID lookup and the combined
ID/source/revision check passed for each cited record below.

| Question | English literal query and returned IDs | Spanish literal query | Exact source and revision | Recovered answer and agent observation |
| --- | --- | --- | --- | --- |
| A. Five principles | `five principles` → `workspace-principles` | `cinco principios` | `workspace-principles` · `2b168f4709af` | The agent recovered P01 design work over administration, P02 human initiative, creativity and decision authority, P03 intuition, evidence and decisions, P04 evolution of the experience and governance, and P05 creative space. |
| B. DGF and Workspace scope | `global dgf` → `dgf-scopes` | `alcance criterios` | `dgf-scopes` · `260041fd7ca6`, `workspace-scope` · `2b168f4709af` | Base supplies the method and empty collections, Global holds reusable reviewed criteria, Product owns local decisions, exceptions and outcomes, and Workspace design governs the Workspace product. The initial conflation of Global and Product was corrected in the second run. |
| C. Navigation, Conversation, Activity | `navigation conversation activity` → `adaptive-proposal`, `workspace-composition` | `navegación conversación actividad` | `workspace-composition` · `26706aece9ff` | Human direction is one rearrangeable Workspace with navigation left, conversation central and narrower contextual Activity to the right as an exploration starting point. Review should give the artifact more room. The agent recovered the three functions and customization in C, and mentioned review expansion in D. The literal hits include a separate proposal. |
| D. Why adaptive | `fixed split` → `adaptive-proposal`, `composition-alternatives`, `composition-set-aside` | `arquitectura adaptativa` | `composition-rationale`, `composition-alternatives` · `26706aece9ff` | Attention shifts between a question and an artifact. Preserve the draft and the thread when moving between them. The agent got the rationale. Its secondary citation pointed to the unvalidated review hypothesis for an aspect covered by the human direction. Literal alternative hits alone omitted the rationale. |
| E. Open personalization | `preferences project` → `personalization-open` | `preferencias proyecto` | `personalization-open` · `8ea318749ad5` | Per-person versus per-project preferences, manual resize during review, when a tree helps, blank writing versus a resumed question, a full editor and fixed widths remain open. The second run supplied these specifics. |
| F. Repository tree | `file tree` → `navigation-tree`, `personalization-open` | `árbol repositorio` | `navigation-tree` · `8ea318749ad5` | The file tree is an optional view to evaluate. The second run identified the source and its status directly. |
| G. Patterns and proportions | `column proportions` → `human-decisions-open` | `proporciones columnas` | `human-decisions-open`, `composition-outcome` · `26706aece9ff` | Experience Patterns and proportions await observation and a human choice. The agent identified the lack of trial results. The implemented interaction services are separate evidence. |
| H. Before components | `fictional reading page` → `first-evaluation` | `página lectura ficticia` | `first-evaluation` · `8ea318749ad5` | Compare the same task with two reading revisions, annotate, return to the draft and check narrow width, keyboard use, focus, project isolation and revision binding. Correct lost text or misplaced annotations before adopting a pattern. The agent captured the evaluation gate and risks but omitted some mechanics and the comparison baseline. |
| I. Next design question | `next question` → `pending-question` | `pregunta diseño pendiente` | `pending-question` · `26706aece9ff` | The agent recovered how a designer can inspect two revisions at reading size, annotate one and return to an unfinished thought. |
| J. Human choices | `human choose` → `human-decisions-open` | `decisión humana` | `human-decisions-open` · `26706aece9ff`, `personalization-open` · `8ea318749ad5` | A human still chooses the first screen, temporary transitions, how preferences apply and persist, navigation views and whether to adopt a tested pattern. The agent recovered these choices. Specific defaults, proportions and components await the trial. |

The five Spanish and five English natural-language questions in each agent
trial were answered entirely in Spanish. The content could be synthesized
in Spanish from pinned records, but the model ignored the request to match
each question's language. The English literal probes all returned relevant
material, with incomplete coverage in B, D, G and J and mixed-status hits
in C. Search terms and IDs in this run were curated, which limits any
claim about relevance for novel questions.

## Isolation and distribution evidence

- The authorized private directory was created outside Git with mode 0700,
  with a 0600 profile and SQLite file. The profile contained only
  `odgi-workspace-development` and read permission. Tests deny other
  products and writes, reject a source outside the allowlist, and preserve
  profile and prior snapshots on failed updates. No private founder,
  studio or other product sources were needed.
- `git archive` of the candidate tree contained 127 files and excluded
  `maintainers/design/`, root `AGENTS.md`, profiles and indexes. From the
  extracted tree, `package.py` produced a 127-entry ZIP and `install.py`
  produced a 33-entry executable. Both inventories excluded the internal
  notes and tools. The distributable practice guides remain available.
- `SHA256SUMS` verified 126 files. Two offline installs built byte-identical
  executables. A fresh project created with the executable from `git archive`
  reported all eight Base DGF collections empty and created no profile or
  SQLite index in its disposable home. The existing 115 Python tests, eight new regressions,
  the exercise, transcript, exchange, both Chrome walkthroughs and Core 0.4
  conformance passed. Conformance covered 28 scenarios and 199 checks.

## Design Learning candidate

A designer closing one session needs to recover earlier reasoning without
restating it or treating a proposal as consent. We hypothesized that a
curated, revision-linked bundle would carry enough context to resume the
next decision. We considered asking every agent to reread the repository,
indexing whole files under one status, and using semantic search. We chose
explicit passages in the existing local Design Memory with freshness checks
and a startup retrieval command.

The deterministic checks recovered the intended records. The initial agent
recovered the question and direction but missed details that were available
only through follow-up queries. Selecting those exact passages for the next
trial improved the answer. The remaining omissions in H and the distinction
between a direction and a hypothesis in D limit reliance on generated summaries.
Designer effort, designer comprehension, broader language coverage and
relevance against new questions are still unmeasured.

Candidate lesson for human review. Include the boundary conditions and open
choices in a small startup context when designers repeatedly return to the
same question. A high-churn project or a fresh line of inquiry may need a
different selection. Compare performance against a reviewer using only
Markdown and Git. Ask an authorized designer to close the session, reopen it
with a second local agent, identify the planned trial and inspect two actual
revisions. Record the time to resume, missed counterevidence and whether they
correctly identify which choices are theirs.

**Recommendation.** Continue with the planned two-revision evaluation.
Before designing components or adopting an Experience Pattern, have a human
verify the evaluation steps against the canonical notes, run the test and
review keyboard use, narrow layouts, annotations and draft recovery. The
continuity result supports running that evaluation while the layout choices
remain open.
