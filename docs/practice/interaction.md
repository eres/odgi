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
project to resume. Each product keeps its slots even when names match.
Use the same explicit instance key and name to share an identity. Omit instance
to rename. Identity is a display setting separate from canonical DGF custody.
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
to discard. Hosts can also call DGF.start(field), DGF.stop(), DGF.cancel().
AudioWorklet requires 16 kHz support. Mono PCM goes to loopback in 20-second
segments regardless of pauses. Segments can split words. Slow processing cancels
when more than three segments would queue. Temporary WAV files are removed on
completion or timeout. Cancellation drops results, an in-flight local process
may finish. Hard termination may require private temp cleanup. Review text for
recognition errors and hallucinations. No interpretation or submission occurs.

Manual check with consent on a trusted machine: deny permission, then allow,
speak both languages separately for over 40 seconds with pauses, stop mid-field,
inspect boundaries and keyboard focus, cancel another take and check microphone
release across tabs. Do not infer acoustic accuracy from synthetic tests.

## ODGI product evaluation · pending

P01, P02 and P05. How can a designer leave and return without losing a thought?
Browser storage would couple drafts to a random port. Account custody and an
explicit binding let a composition recover editable words. Objection: shared
devices expose drafts to the account, and per-input writes can lag. See
test_interaction.py for contrast and concurrent project cases, check-interaction.cjs
for keyboard and synthetic audio. No observed designer outcome yet. Candidate
lesson for short local drafts: recovery may reduce interruption, unless version
conflicts add work. Compare interruption and recovery with long drafts in each
prototype. ERES retains the choice of affordance, shortcut and composition.
