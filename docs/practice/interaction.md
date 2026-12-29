# Interaction services v1

Experimental, independent of the final composition. Start an installed project with
`odgi ui`. The existing session and origin checks protect the same-origin JSON API.
All three compositions can use the browser adapter below. No new navigation is required.

```js
let s = await DGF.read()
s = await DGF.change(s, "activate")
s = await DGF.change(s, "identity", {instance:"atelier", name:"Atelier DGF"})
s = await DGF.change(s, "preferences", {appearance:"system", accent:"#007067", shortcut:"J", language:"es"})
DGF.configure(s)
const draft = DGF.bind(emptyTextarea, s, "idea")
await draft.reference(["Purpose.md"]) // only mapped names, no contents
const reviewed = await draft.review() // the host asks before acting
```

Use one active composer at a time. Bind an empty field. Preserve the original on
error. Await review before navigating, then detach. Cancel and recover via
`await draft.cancel()` and `await draft.recover()`. One recovery slot per draft,
replaced at the next cancellation. The default prompt is “Escribe una idea o pregunta.”
Refresh after other writes. Copy unsaved text before reconciling a stale version.
A project switch uses the existing launcher and a separate session. Compare
`s.active` (last explicit activation) with `s.product` (bound root). The former
is an opaque hint, never permission to open a directory. Reopen the corresponding
project to resume. Each product and instance pair keeps its slots even when names match.
Use the same explicit instance key and name to share an identity. Omit instance
to rename. Pass `{useDefault:true, name:"Book"}` to return to the original instance. Detach the old field and bind a fresh empty control after switching. Identity is a display setting separate from canonical DGF custody.
Back up the private plain-text ~/.odgi-local/interaction-v1.json with custody.

Use light or dark tokens for the selected appearance, following matchMedia
(prefers-color-scheme: dark) for system. Pair text and accent with surface,
onAccent with accent. The original swatch alone has no contrast guarantee.
Use s.accents or six-digit hex. Reset personal settings with DGF.change(s, "reset").
No prototype styling is applied to the current workspace.

## Dictation

Set ODGI_WHISPER_BIN to the absolute path of a trusted local whisper-cli and
ODGI_WHISPER_MODEL to an installed multilingual model before launch. No downloads.
Grant microphone access on loopback only. Configure en or es. The optional
Ctrl+Shift+letter binding runs inside focused text controls only, disabled by
default. Choose an unused chord for the browser and OS. Repeat to stop, Escape
to discard the active take. Hosts can also call DGF.start(field), DGF.stop(),
DGF.cancel() and DGF.recover(field). Use an editable text input or textarea.
The existing workspace registers no global shortcut. A host that moves focus
away from the field interrupts recording. Keep focus there during a manual stop.

AudioWorklet requires 16 kHz. The browser queues up to three mono PCM segments
of 20 seconds each including pauses. Recognition runs in order over loopback.
A fourth outstanding segment interrupts capture. Each successful nonempty
result is checkpointed before the response. The service skips only all-zero PCM.
On a local multilingual Whisper trial, 2.2, 5, 15 and 20 seconds of digital
silence each produced a spurious music tag without that guard. A 185-second simulated browser recording still produced a spurious tag on nonzero audio. Background noise,
quiet speech, fixed boundaries and mixed languages still need review. No word
or label is filtered. Choose the language for each take.

### Recovery contract

| Event | Behavior |
| --- | --- |
| Normal stop | Insert once at the original cursor without removing selected text. Only an input event fires. Review before confirming. |
| Technical interruption or backlog | Stop the microphone and offer completed segments as incomplete. |
| Whisper error | Preserve prior results. A first failure has no text to recover. |
| Focus changes or field disappears | Stop. Refocus an appropriate field in the original context to review. |
| Device disconnects | Interrupt and release the lease. Never restart automatically. |
| Product or instance changes | Recovery stays with its original project and instance. Reopen that context. |
| Deliberate Escape or DGF.cancel() | Remove the active checkpoint. Late recognizer replies cannot recreate it. Verify any cleanup error before leaving. |
| Reload or crash | Refocus a field after reopening the same project. A lost connection can hold the recording lease for up to 120 seconds. |
| Manual edits during recognition | Preserve the edits. Offer a complete result for manual insertion if the take finished successfully. |

Expand the recovery summary to inspect literal text. Copy leaves the checkpoint
available. Insert uses the original position for an unchanged live target or
the chosen cursor in a new or edited field. Discard deletes that take. Recovery
never submits a form. A host may also request recovery on focus. A complete
transcription means all submitted segments returned, with no guarantee of accuracy.

The local account stores text only in owner-only files under
`~/.odgi-local/voice-recovery`, separate from the draft and project journals.
Exclude this temporary directory from backups. Successful insertion removes
the checkpoint after a bound draft save. A competing insertion waits up to
30 seconds for an interrupted claim. If the browser dies between insertion
and acknowledgement, compare the restored draft before inserting again.
Records expire after 24 hours. The next recovery lookup for that scope removes
expired records. No background service runs while ODGI is closed.
Cancellation and close notifications require a reachable local server. On an
uncertain close inspect pending text and discard explicitly. Audio not yet
transcribed cannot be recovered. Temporary WAV files are removed on return or
timeout. A hard process kill can require private temp cleanup.

Run `node check-dictation.cjs` and `node check-ui.cjs` with the browser setup
in the offline workflow. The former reproduces the second-segment failure.
The latter runs simulated failures through installed custody and a real
worklet with a synthetic microphone. With explicit consent, check permission
denial and revocation, device loss, real pauses, acoustic accuracy, keyboard
focus and comprehension of complete versus incomplete with people.

## ODGI product evaluation · pending

P01, P02 and P05. How can a designer leave and return without losing a thought?
Browser storage would couple drafts to a random port. Account custody and an
explicit binding let a composition recover editable words. Objection: shared
devices expose drafts to the account, and per-input writes can lag. See
test_interaction.py for contrast and concurrent project cases, check-interaction.cjs
for keyboard and synthetic audio. The two-segment regression lost the first result before checkpointing. Scripted recovery now retains it. No observed designer outcome yet. Candidate
lesson for short local drafts: recovery may reduce interruption, unless version
conflicts add work. Compare interruption and recovery with long drafts in each
prototype. ERES retains the choice of affordance, shortcut and composition.
