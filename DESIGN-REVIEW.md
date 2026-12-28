# Workspace design review

The [first candidate](screenshots/studio-before.jpg) placed setup and technical
choices close to the first decision. Repeated navigation and similar button
weights competed with the question. Attaching an existing document required
knowing its relative path. A returning author needed to distinguish an event
from the version they approved.

## Three treatments of the same starting question

These are Chrome renders of the installed fictional project with temporary
layout overrides. The judgments below are design review, without participant
data. We compared first-action clarity, scanning, visual competition and
adaptation to narrow screens.

| Treatment | First action and scanning | Visual cost and small screens |
| --- | --- | --- |
| [Essay](screenshots/studio-essay.jpg) | Sequential reading puts the question first. Each explanation takes another stop. | Quietest surface, longer scroll. |
| [Chooser](screenshots/studio-chooser.jpg) | Four distinct targets are easy to locate. Their reading order is less clear. | Box edges compete with the words. The grid must collapse. |
| [Index](screenshots/studio-index.jpg) | A stable question anchors four aligned verbs and their outcomes. | Thin dividers define targets. A single column preserves order on mobile. |

We chose the index. The note stays editable with one primary save action.
The project menu folds away. Advanced setup remains available. Discovery
opens an inventory with explicit selection, then review, then save.

## Second pass

| Task | Desktop | Mobile |
| --- | --- | --- |
| Start | [1280](screenshots/studio-routes-1280.jpg) | [390](screenshots/studio-routes-390.jpg) |
| Write | [1280](screenshots/studio-note-1280.jpg) | [390](screenshots/studio-note-390.jpg) |
| Inspect sources | [1280](screenshots/studio-sources-1280.jpg) | [390](screenshots/studio-sources-390.jpg) |
| Return | [1280](screenshots/studio-return-1280.jpg) | [390](screenshots/studio-return-390.jpg) |

Separate AI visual review led to underlined secondary actions, a smaller
return heading, folding the picker after adding sources and better mobile
wrapping. These images precede the last change making Continue in Foundation
a primary button. The browser job captures the current build in its PNG artifact.

Separate AI technical review covered file boundaries, changed references,
private exports, picker startup and stale adviser requests. Tests exercise
a fictional library and reading room. Browser file selections use Playwright,
drag uses a synthetic event and native desktop dialogs use doubles.
Manual macOS interaction, assistive technology and delayed recall still need
human verification.
