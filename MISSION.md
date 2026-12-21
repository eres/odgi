# Implementation and acceptance ledger

Public baseline bd9faaf5c99d1842990433ae9acb59d25210e0e8, 2026-12-21, macOS arm64, Python 3.14.6.
From a fresh public clone, python3 -B with package.py verified 35 files,
conformance.py passed 28/28 scenarios and 199 checks, test_bicycle.py passed 34 tests.
The transcript and exchange pipe in CI also ran successfully.

## Plan in roadmap order

| Step | Observable acceptance | Counterexample to reject |
|---|---|---|
| Core | Independent snapshot codec and stores, both directions, exact displays | Unauthorized fork poisons history, a command gains power |
| CLI | Offline executable, restart, human challenge and review, check, exchange | Missing custody reopens a held choice |
| Starter | Preview and adopt three layouts without rewriting files | Cancellation or retry damages edits |
| Advisers | Replaceable opt-in adapters, inspect and cancel across processes | Stale response displayed after redirect |
| First use | Run isolated installs and compare to Git and notes | Simulations presented as adoption |

The reference host assumes trusted test envelopes and an in-memory supervisor.
Do not expose that interface to projects. Keep the pinned oracle and schemas untouched.
Separate historical interchange from local persistence and optional provider policy.

### 1 · Before implementation (fresh agent core_before)

High risk. Bind the audience and purpose outside the wire. Withhold unauthorized collisions
before lineage and unsafe dissent before any display. Recheck withdrawals. Returned data must
not mutate history or grant power. Even a successful HTTP status can hide a sign-in page.
Check actual anonymous content and test a protected hold even when access passes.

### 1 · After implementation (fresh agent core_after)

Clean clone 837f429. Five tests, 59 pinned steps per path, 199 baseline checks,
34 Bicycle tests and 41 inventory entries passed. A new 15-step contested folio
case agreed on withdrawal, unauthorized collision and suspension. Low severity.
A missing fixture facts object crashed the adapter. Default missing context to
refusal and retest with a bare envelope. Add the exchange suite to CI.

### 2 · Before implementation (fresh agent cli_before)

Critical. A second objection or edited principle between review and confirmation must
invalidate the review. Independent disposition leaves the choice open until a separate
commit. A lost marker or private state must never silently reset holds. High risk.
Serialize on a stable lock, kill around replacement and reject stale retries.
A single account can record an outside review but cannot prove its independence.

### 2 · After implementation (fresh agent cli_after)

Clean d887403 install. High risk. A broken link blocked a challenge and identical
projects accepted each other's revision. Persist before reading observations, mark
unavailable samples unknown, bind revisions to project token and decision ID, and
block commitment and export across aliases within one project. Medium. Empty
authorization accidentally printed a preview. Fail closed. Retest in test_project.py.

### 3 · Before implementation (fresh agent starter_before)

Critical. Setup locks themselves write, so preview and cancellation must run before
locking. Recheck paths after consent. Resume the same pending plan without replacing
existing files or clearing holds. High. Reject duplicate paths, links and traversal.
Compare dirty Git state, Unicode mappings and private home before and after cancellation.

### 3 · After implementation (fresh agent starter_after)

Clean f1b4579. Five Starter and six CLI tests passed. High. A guided retry
misidentified created files as a different map. Reuse the saved plan. Refuse
a template that would supply its own passing observation. Medium. Report the
current rule and preserve even deleted mapped documents on a completed rerun.
Retest the lens and visibility cases in test_starter.py.

### 4 · Before implementation (fresh agent advice_before)

Critical. Serialize invocation and display with holds, without blocking cancellation
while waiting for an answer. Race two sends, interrupt after receipt, challenge and
replace the provider while it waits. High. Constrain destinations, explicitly opt
into credentials, reject malformed replies and test hostile text. No live claims.

### 4 · After implementation (fresh agent advice_after)

Clean ec1bf97. Six supplied tests passed. Four concurrent sends made one POST.
Independent local TLS probes with disposable credentials found cancellation
blocked during connection setup (medium) and credential echoes possible (low).
Connect outside the lock and verify again before sending. Reject exact key echoes.
Medium. Refused, truncated, nonstandard JSON and length-limited answers surfaced.
Add regressions and reject all four. Real providers and semantics remain unverified.

Cross-version check. Apple Python 3.9.6 wrote bytecode caches during dry-run.
Use an isolated -I -B launcher. The same 24 project, Starter, exchange and adviser
tests then passed with /usr/bin/python3 and PATH=/usr/bin:/bin.

### 5 · Before implementation (fresh agent evaluation_before)

Critical. Extract, verify and install the ZIP with a fresh home. Move its source
and run separate processes. Adopt a dirty, mapped Git project with Unicode paths
and check the staged and edited bytes. Exercise a passing check alongside an
unrelated objection that changes the design. Compare with maintained notes,
identical bytes and respectful review. No inference about human behavior.

### 5 · After implementation (fresh agent evaluation_after)

Clean 7a7a4b4, Python 3.14.6, Git 2.54.0. The exercise and README ran.
Medium. The quilt case allowed a whitespace-only rationale through confirmation
and export. Refuse blank choices and reasons at the project layer and leave
Core unchanged. Improve the comparison by copying the authorized notes excerpt
to a separate folder and checking its bytes and unchanged local mandate.
