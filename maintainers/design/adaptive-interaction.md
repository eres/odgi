# Adaptive interaction model · working draft 0.1

2026-12-30 · [Continuity and decision status](continuity.md) · [Workspace principles](../../docs/practice/workspace-design.md)

The design direction is one adaptable workspace. The behavior below is a proposal for testing. It does not specify an implementation, a Core requirement or a default for an adopter's DGF.

## Three functions, variable placement

| Function | What the person can do | What matters when space is scarce |
| --- | --- | --- |
| Navigation | Switch projects, browse grouped sources, resume a thread or open settings. | Keep the current project identifiable and provide a way back to navigation. |
| Conversation | Capture an idea privately, dictate, question a suggestion or discuss a selected revision. | Preserve original words, the draft and an accessible way to resume. Writing works without an adviser. |
| Activity | Inspect an artifact, review changes, annotate, compare and follow up on a decision. | Identify the artifact, revision and reason for attention. Allow an empty state. |

The same artifact can appear in Navigation as a source and in Activity as the object under review. Opening it should resolve to the same source and revision. A project file tree is an optional view to evaluate. Grouped design documents should work without a hosted repository.

## Candidate pattern · review and return

**Situation.** A designer is writing a question and opens a changed interface. They need to inspect details, compare the previous revision and explain an observation without losing their place.

**Alternatives.** A temporary expansion keeps the discussion alongside the work when possible. A dedicated review surface uses the available width and provides a return action. Compare both with a fixed split as a baseline. Test stacked and side-by-side revisions at usable reading sizes.

**Composition.** Treat a saved arrangement and a temporary change of focus separately. Keep the user's chosen placement when deciding what to reduce. Prefer an explicit review action for the first trial. Background updates should never move focus or rearrange the workspace.

| Event | Proposed response | Invariant |
| --- | --- | --- |
| Open a question | Show the current project, writing area and relevant work. Let the person begin immediately. | No setup, AI response or pending task is required. |
| Open a revision for review | Save the current arrangement and focus. Expand Activity. Reduce Navigation first when appropriate, then Conversation if needed. | The question, draft and selected revision remain recoverable. |
| Compare | Show two labeled revisions. When they cannot both be read, offer stacking or switching with the same passage anchored. | Never substitute a newer revision silently. Identify missing evidence. |
| Annotate | Bind the note to its artifact, revision and target. Offer discussion explicitly. | A note stays distinct from an adviser suggestion and from a decision. |
| Receive an update | Indicate what changed and let the person choose when to inspect it. | Keep the inspected revision stable. No automatic approval, dismissal or focus change. |
| Return | Restore prior placement, selection, reading position, input and keyboard focus where available. | If the target disappeared, explain why and focus the nearest meaningful control. |
| Change project | Resolve unfinished input and active dictation before leaving. Use the destination's own session and authorized sources. | Never carry drafts, attachments or analysis permissions into another product. |

A narrow screen may show one function at a time. Keep a visible return action and a keyboard route to each function. Collapsed content leaves the tab order. Resizing must have an alternative to dragging. Test zoom, keyboard navigation and reduced motion.

## Personalization to investigate

Start with a usable composition. Try reordering Activity sections, moving Conversation to the right, putting the artifact in the center, collapsing a region and restoring defaults. Keep project identity, source status and decision authority discoverable in every arrangement. Restoring layout defaults must preserve work.

Open questions include whether preferences apply per person or per project, how to handle a manual resize during temporary review, when a file tree helps, and whether a returning designer prefers an empty writing area or a resumed question. A full layout editor and fixed widths remain undecided.

## First evaluation

Use a fictional reading page in two revisions. In one, a discovery link interrupts the poem. In the other, it follows the last line. Keep the task identical across layouts.

1. Type an unfinished question. Open the changed page and locate the link in both revisions.
2. Annotate one revision, introduce a newer revision and return to the draft. Ask which revision the note belongs to and what has been approved.
3. Repeat with Conversation on the right, at narrow width, and using only the keyboard. Switch to an unrelated project, then return.
4. Check for lost text, misplaced annotations, unexpected focus changes, cross-project disclosure and unnecessary steps to resume. Record any confusion in the designer's words.

Record the composition, revision, viewport, input method, expected behavior, actual observation and counterevidence. Losing a draft or attaching a note to the wrong revision warrants correction before adopting a pattern. Compare ease of inspection and recovery before deciding which behavior to keep. No trial results have been recorded here.
