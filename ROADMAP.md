# Open Design Governance Initiative (ODGI) roadmap

## What should someone be able to do?

A designer opens an existing Git repository, points to a principle in their own Markdown and records why it matters. A collaborator questions a proposed change. The designer can pause it, examine evidence and revise the decision. A second tool can read the approved portion of that history without acquiring authority over the project.

This is the target workflow. It must work locally without a paid service, an AI model, a private framework or a required document layout. A team can build its own design governance framework and keep using its files if it removes ODGI.

## Next decision — try the existing Workspace before changing it

Can someone express a design intention, inspect the rule it affects and leave a disputed change pending without assistance? Use the current [Workspace](WORKSPACE.md) and [Starter](STARTER.md) first. Keep the installed interface, Core v0.4 and default authority policy unchanged during the exercise.

### Two starting points available today

Use separate disposable folders with the installed CLI. Set `SOURCE` to the absolute path of the verified distribution. Run the setup commands inside their respective folders, preview first, then apply only after inspecting the plan.

| Route | Preview | Apply | What to look for |
| --- | --- | --- | --- |
| A · Define your own practice | `odgi init --name archive --dry-run` | `odgi init --name archive --yes` | Eight editable prompts. Write your own promise in governance/Principles.md. No product check is configured. |
| B · Adapt a reference practice | `odgi init --config - --dry-run < "$SOURCE/examples/archive.json"` | `odgi init --config - --yes < "$SOURCE/examples/archive.json"` | Four example documents and an access check. Review Principle.md. Missing observations leave the check indeterminate. |

The archive is a small fictional example. Its roles and principles are suggestions. Evaluate whether it gives enough guidance to adapt a method. Repeating setup should preserve edits. These routes differ in content and check configuration, so a time difference alone cannot establish which is better.

### Founder exercise · 15 minutes

Use the same task in both folders. Open each with `odgi ui` from its own root, one session at a time. Keep session links and observations private. Start the clock after setup.

- **0–6 minutes, A.** A community archive wants people to browse anonymously. Someone suggests requiring an account to see high-resolution scans. Capture the proposal and a concern, leave it undecided and explain what currently applies.
- **6–12 minutes, B.** Repeat with the example. Notice what you keep, change or discard. Distinguish the active principle, the proposed exception, the product observation and the objection.
- **12–15 minutes.** Reopen one project. Find the reason and concern. Describe who can act next. Compare with how you would handle the same task in ordinary notes. Record any assistance, uncertainty or abandoned task. Keep interpretation separate from observed behavior.

Record setup effort separately. This is an exploratory walkthrough with a learning effect. It cannot establish independent adoption or comparative usability.

### What the evidence can trigger

- If the workflow is clear, retain it and document any useful setup guidance. Close the pilot with a short decision record.
- If someone gets stuck, locate the first breakdown in setup, navigation, document editing or decision authority. Reproduce it and retest the smallest targeted change. Treat confusion about approval or disclosure as a priority.
- **IG-01 · Purpose-driven navigation.** Organize work around the intended outcome. Surface related principles, guidelines, contracts and evidence in context. One canonical document may serve several areas. Test discoverability before selecting a layout.
- **IG-02 remains paused.** A conversational center, a three-panel layout and adaptive resizing remain hypotheses. Decide whether they belong in a particular host after the pilot.
- **C · Assisted interview and Agent Kit are deferred.** Revisit only after A and B reveal a specific unmet need. Any future assistant must keep suggested content editable and leave approval with the person.

## Public components and boundaries

| Component | Responsibility | Status |
| --- | --- | --- |
| [Core](protocol/ODGI-CORE-v0.4.md) | Define how tools handle one human choice, optional advice, objections and selected history. The host supplies product rules and verifies local authority. | Experimental v0.4 with Bicycle as a reference implementation |
| ODGI CLI | Install and run a local project workflow, inspect evidence, resume a choice and exchange approved history. | [Local experimental workflow](CLI.md). The existing [driver](DRIVER.md) runs controlled experiments with trusted test inputs. |
| ODGI Starter | Help a person create or map their own files, principles, roles and optional integrations through the CLI. | [Experimental setup](STARTER.md). Templates are optional and carry no authority. |

[Workspace](WORKSPACE.md) is the optional local interface for inspecting, editing and contesting decisions using the same controls as the CLI. A future Agent Kit could help other tools operate these public interfaces. Each adopter owns its methodology, design intelligence and operational tools. Public use must remain possible without them.

Use one new fictional case throughout. A community archive allows people to browse without signing in. A proposed change adds a sign-in wall. The archive supplies a check for anonymous access. A contributor can also object even when that check passes. This lets us test product quality and human agency separately.

## Delivery order

Each milestone ends with a runnable example, a failure case, documented limits and reproduction steps from a clean checkout. Keep the [Bicycle quickstart](QUICKSTART.md) working throughout. See [implementation and reviews](MISSION.md) for the tested scope.

### 1. Core — prove a second tool can use the contract

Build a reader from the published specification and schemas without importing the reference decoder. Run the existing exchange cases and a previously unseen archive example. Compare what both readers reveal, withhold or quarantine. Include a wrong recipient, a known withdrawal before a repeat read and conflicting histories. Confirm that imported reasons grant no local role.

Record implementation provenance, disagreements and information lost. A second code path by the same team still needs external replication. Keep v0.4 expectations fixed. Document ambiguities separately for [review](GOVERNANCE.md).

### 2. CLI — carry one decision across sessions

Provide a documented local install and an offline path. From an existing project, link the archive principle to a proposed decision, its reason and a host check. Show the difference between a failed check, missing evidence and an unresolved objection. Restart the process and verify that the decision and any hold survive. Demonstrate a human resolution and a selective export to the second reader.

Test interrupted writes and unavailable trusted state. Fail closed when authority or recovery cannot be established. Keep local storage separate from the v0.4 exchange format. Never take trusted permissions from an imported record or expose the test driver as a project service. Document which identity assumptions the local demonstration relies on.

### 3. Starter — let someone bring their own practice

Offer a guided setup (proposed entry point `odgi init`) and a repeatable noninteractive equivalent. Support an empty directory and an existing Git repository. Let people write their own principles, map existing Markdown, name decision makers and define how to raise an objection. Explain how the host verifies those roles. Preview changes before writing.

Run setup twice. Verify that existing edits, Git history and unrelated files survive, that cancellation leaves no changes and that no commit, push or network request occurs automatically. Repeat the CLI example with a different layout and vocabulary. Remove ODGI and confirm the human-readable rationale remains usable. Keep sensitive material out of tracked files.

### 4. Optional advisers — change providers without changing authority

Use an explicit adapter boundary for agents, local models and hosted providers. Keep advice off by default. Show the selected context and destination before disclosure. Keep credentials outside tracked files. Test refusal, interruption before and after sending, a late reply after redirection and provider failure. Explain what has already left the device.

Repeat the same decision with no adviser, a local model and a separately authorized provider. Record which integrations actually ran. A scripted response only establishes simulator behavior. Advice alone must never approve a change or clear a hold.

## First use and independent evaluation

The founding team will use the public workflow first in its own design practice. Keep private project content and credentials outside this repository. Publish only cleared, reproducible fictional examples. If a private dependency is essential, the public milestone remains incomplete.

Then invite an unaffiliated designer to use only public instructions and a different methodology. Compare the same handoff against well-maintained Markdown, Git, agent instructions and identical product checks. Record time, assistance, missed regressions, lost reasons and whether an objection actually changed the outcome. Report where simpler tools work as well or better. A successful internal run alone cannot establish adoption.

## How to review each milestone

1. **Challenge the design before implementation.** Identify a counterexample, the human or product promise at risk and an observable failure. Write the expected outcome before changing code.
2. **Challenge the result from a clean checkout.** Reproduce the workflow without private dependencies, try a new failure case and compare the result with the original expectation. Record commands, versions, findings, fixes, retests and unresolved risks. Distinguish self-review from independent review.

One implementation session can cover several milestones in order. Keep each change separately reviewable. If a prerequisite fails, mark dependent claims unverified. A human reviews any change to protocol meaning, authority or disclosure before adoption.

## Evidence available today

### Project workflow

Run `python3 -B exercise.py` for both layouts, decision revision, selective handoff
and the Markdown comparison. [Evaluation](EVALUATION.md) separates automated
observations from pending founder and participant studies. [Interoperability](INTEROP.md)
covers both snapshot directions within this development effort. [Advisers](ADVISERS.md)
covers a simulator and controlled HTTP peers. Live model verification remains open.

### Working in Bicycle

| What you can observe | How to check it |
| --- | --- |
| Preview and cancellation preserve stock. The shortcut takes a packet too soon. | Try [Bicycle](Bicycle.html) and run `python3 -B conformance.py --trace shortcut --verbose`. |
| A person can decline advice, interrupt before or after sending, or redirect it. A protected objection still blocks a decision. | Read the [transcript](TRANSCRIPT.md), then run the `pause-first`, `release-first` and `recourse` cases. |
| A second library can receive a reason or safe dissent without gaining a role. Conflicting histories can be isolated. | Follow the [reader example](QUICKSTART.md) and inspect `round-trip`, `permissions` and `fork`. |

The reference adapter passed 199 checks across 28 supplied cases. The reader and host share a decoder and development team. Automated browser checks cover selected keyboard and pointer paths in Chromium. These results concern the example and its test inputs.

### Where the Bicycle experiment stops

There is one temporary choice and one request for seeds. The interface offers two preset directions. It cannot measure originality, consent, effective recourse or the value of a design. A script plays the adviser and the reviewer. Real identities, permissions and evidence would need independent verification. There is no durable recovery after process loss, distributed withdrawal service or production deployment. See [provisional interpretations](DRIVER.md#limits-and-open-interpretations).

### Questions for independent work

1. **Can another tool interpret the record?** Build a reader from the specification and schemas alone. Compare both directions with a new fictional case, then exchange unseen cases. Try a withdrawn permission and an objection that cannot safely travel. Report any assistance, version, direction, differences and information lost. A future design tool could import just the reason for a change while keeping its own criteria and authority.
2. **Who can change the outcome?** Compare the same handoff with ordinary notes. Can someone outside the original decision identify a disputed premise and affect what happens next? Measure time and effort by role, including people who chose silence. Equal or better results with notes would matter.
3. **Is the experience accessible?** Check spoken feedback, reading order, magnification and alternative inputs. Can someone predict the difference between previewing and confirming, or between interrupting before and after sending?
4. **Does real advice change the result?** Separately examine persuasion, premature suggestions and replies after interruption. A model test alone cannot establish human agency.

No unaffiliated implementation study, participant study or live model evaluation has established these outcomes. Human research would need consent, safe handling and separate approval. These are opportunities, without a promised delivery date. Start with [a local reproduction or fictional counterexample](CONTRIBUTING.md).

### 5. First workspace experiment

[Local workspace](WORKSPACE.md) and [self-governance exercise](SELF-GOVERNANCE.md)
are available for review. Verify the public install, cross-interface hold,
renewal after a change, cancellation, scoped handoff and withdrawal in a
disposable project. Keep Core fixed. Next, have the founder challenge the
interaction and compare the work with ordinary notes before considering an
independent, consented evaluation. Human outcomes and adoption remain open.
