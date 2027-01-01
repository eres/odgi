# Adaptive Workspace · maintainer evaluation 0.1

## Design record before construction

The designer wants to inspect a change while an idea is still forming.
Preserve their own words, the location of the evidence and the freedom to defer.
Use the [agreed criteria](../../../docs/practice/workspace-design.md),
[Base DGF](../../../docs/practice/base-dgf.md) and
[proposed behavior](../adaptive-interaction.md). The
[continuity challenge](../continuity.md#design-memory--continuity-challenge--2026-12-31)
suggests a reason to show authority with a source. Its lesson remains a candidate.
The present brief substitutes Workspace for the fictional reading page. Keep the
latter question for a later transfer test. No prior decision is superseded.

| Candidate and need | Alternatives and reuse | Evidence to seek |
| --- | --- | --- |
| P01, P05 · open and return without setup | A expands Activity, B dedicates the surface, C keeps the split. A new temporary arrangement is needed because the stable host lacks a comparison surface. | Actions, lost place, reading effort and interruption |
| P02, P05 · preserve unfinished expression | Reuse the #10 prompt, speech binding and recovery. Keep separate browser drafts for each trial and discussion, including caret and scroll which the service slots omit. A shared composer could displace the idea. | Literal text, selection, focus and scroll after return |
| P03, P02 · locate and discuss evidence | Use named regions in two bounded, responsive specimens. Pixel pins drift under reflow. A revision-specific inspector separates observation, interpretation, proposal and human disposition. | Ask which element carries the note after switching versions |
| P04, P01 · test changes reversibly | Native controls and keyboard separators, grouped sources or a file view. Keep a separate exploration session instead of a layout editor. | Restore the default and check work survives |
| P03, P04 · inspect rationale on demand | Reuse #11 Memory via #13 read-only resume. Keep #12 analysis out of decisions. No automatic retrieval of personal material or model submission. | Distinguish recorded principles, direction and hypotheses |

The eight collections guide this record. Principles and interaction guidance
come from the sources above. Patterns, visual tokens and component behavior
are experimental. Evaluation supplies observations, Memory supplies provenance,
and any proposed Learning requires counterevidence and a separate review.

## Run from a source checkout

```sh
python3 -B -m maintainers.design.adaptive.server
```

Open [the trial](http://127.0.0.1:3879/) in a dedicated browser profile.
Stop with Ctrl+C. Keep the same host, port and browser profile to resume.
There is no build step. Optional arguments and environment variables follow.

- Pass `--profile "$HOME/.odgi-workspace-continuity/profile.json"` only for
  an existing, authorized [Workspace profile](../workspace-memory.md).
  Design Memory invokes the read-only adapter on demand. The five principle
  titles always come from reviewed source passages in the checkout.
- Set the absolute paths for `ODGI_WHISPER_BIN` and `ODGI_WHISPER_MODEL` as
  in [interaction services](../../../docs/practice/interaction.md). For
  already installed Python Whisper, set the binary to
  `$PWD/maintainers/design/adaptive/whisper-local`, the model to a trusted
  local multilingual weights file and `ODGI_WHISPER_PYTHON` to the absolute
  interpreter path. This alternative needs ffmpeg on PATH. Use the mic button
  twice to start and stop, or Escape to discard. Review the words before sending.
- Repeat `--model NAME` for each trusted, installed local Ollama model to
  allow. The server queries loopback tags only with this option. The initial
  selection is always Nativo. Confirming a request passes the current message
  alone to the local Ollama codec. No automatic context, tools, credentials
  or governance writes. Verify local model configuration and retention first.

## Protocolo de evaluación humana

Usa un perfil de navegador limpio por participante. Mantén constantes el equipo,
el ancho, el tema y la tarea. Alterna el orden A/B/C entre participantes.
Usa un texto de prueba y conserva las palabras de la persona al tomar notas.
No introduzcas información confidencial.

1. En **Evaluar**, activa la medición solo con consentimiento. Cierra el diálogo.
   Escribe una idea incompleta, selecciona una frase y recuerda dónde estabas.
2. Abre la primera propuesta de **Pantalla inicial** en Actividad. Pulsa
   **Comparar**, alterna 01 y 02 y vuelve a comparar. En pantallas estrechas
   desplázate entre las dos superficies apiladas. En C puedes arrastrar el
   separador o usar Tab y las flechas izquierda y derecha.
3. En 02 retoma la conversación. Pulsa **Anotar** y elige el hilo anterior.
   Clasifica la nota. Vincula un principio si corresponde. Guarda y elige
   **Discutir en conversación**. Añade un comentario y empieza otro.
4. Pulsa el icono de flechas circulares de la revisión. Vuelve a escribir
   mientras llega el aviso simulado. Comprueba el foco. Cambia a 01 y
   explica a qué elemento pertenece la nota. Abre la nota desde el final
   de Actividad y registra una decisión de prueba o déjala pendiente.
5. Pulsa **Volver**. Comprueba texto, selección, posición y foco.
   ¿Qué interrumpió tu trabajo? ¿Podías leer ambas propuestas? ¿Qué quedó
   aprobado? ¿Cuánto esfuerzo te costó retomar el hilo?
6. Anota las respuestas en **Evaluar** y pulsa **Finalizar prueba**.
   Repite con las otras dos composiciones. Registra la preferencia y sus
   motivos después de probar las tres. Descarga el JSON desde **Evaluar**.
7. En **Libre**, prueba el intercambio de posiciones, el orden de Actividad
   y el árbol de archivos. Cambia de producto y vuelve. Restaura la composición
   y comprueba que se conservan los textos y anotaciones.

## Technical boundaries and limitations

- **Real, local** · User text, references by name, separate annotation
  discussions and human dispositions persist in browser localStorage per
  origin, product and composition. Plain text can be read by that browser
  profile. No device sync. Use one tab per trial. A stale tab warns before
  replacing newer stored work. Copy unsaved text on storage failure. Keep
  a trusted local account and loopback only. Local processes can invoke
  this experimental host. It has no remote authentication.
- **Real, optional** · Speech uses the existing worklet, lease, recognizer and
  recovery service in isolated worker homes under `~/.odgi-adaptive-trial`.
  Scopes separate browser identifier, product and composition. Interrupted
  takes require manual review within that scope. Checkpoints can contain
  plaintext. The host limits active worker scopes to 32 per launch. Restart
  for more. Browser support, permissions, recognition accuracy and latency
  vary. Local model replies stay suggestions. A navigation during a pending
  reply can lose the reply. The original sent message is retained.
- **Simulated** · The two proposals, recent conversation seeds, product for
  isolation testing and timed update are fixtures. The specimens exercise
  named regions and bounded controls. They share the same renderer in all
  trials. Sources are a curated view with short summaries. File browsing
  cannot read arbitrary local paths. A reference stores its name only.
- **Experimental** · Button activations and resizes count as actions.
  Keystrokes and individual pointer movements are excluded. Times are elapsed
  wall time from enabling measurement, including pauses. The summary uses the
  most recent start. The JSON contains stage events, viewport widths,
  completion flags and explicit survey responses. Never put private material
  in survey fields. The export excludes drafts, attachments, audio, message
  text, sample inputs, annotations and dispositions. Context loss, precision,
  readability, effort and preference still require human judgment.
- The host has no canonical decision route. This directory is excluded from
  Git exports and the distribution inventory. No framework, principle,
  component contract or pattern is adopted. No human outcome has been recorded.

## Reproduce checks

With Playwright and its Chromium and WebKit browsers already installed, start
the server without optional services. Run from the checkout root.

```sh
node maintainers/design/adaptive/keyboard.cjs
CAPTURES=/tmp/adaptive-shots node maintainers/design/adaptive/check.cjs
WEBKIT=1 node maintainers/design/adaptive/check.cjs
python3 -B -m unittest discover
python3 -B -m unittest maintainers.design.test_workspace_memory
python3 -B package.py
```

The scripted checks use synthetic input and fresh browser contexts. Chromium
uses a temporary extension for actual 200% tab zoom at 1440 × 900. WebKit
uses the equivalent 720 × 450 viewport. Laptop and phone sizes are emulated.
The browser checks cover 1440, 1512, 1280, 1024, 390 and 320 CSS pixels,
light and dark surfaces, reduced motion, keyboard actions, exact recovery of
a long draft and backward selection, note anchoring, passive updates, isolation,
customization and export. They cannot establish preference or physical-device
usability. The focused keyboard check runs with normal motion and measurement off.

[Start](screens/A-1440-start.png) · [Expansion](screens/A-1440-open.png) ·
[Comparison](screens/A-1440-compare.png) · [Dedicated](screens/B-1512-compare.png) ·
[Persistent split](screens/C-1280-open.png) · [200% annotation](screens/A-720-annotate.png) ·
[Phone](screens/B-390-open.png) · [Return](screens/A-1440-return.png)
