# Products and initiatives

Run `odgi workspace` from the installed executable. Open http://127.0.0.1:3881/.
Use `--port 0` to obtain a free port. Stop with Ctrl+C. Restart the same command
under the same account to resume. The previous `odgi ui` command still opens
one project's Foundation, evidence and decision tools.

## One product, many objectives

A Product DGF owns the framework. An initiative names one bounded objective.
It has a working conversation and an [exportable Brief](initiative.schema.json).
It has no independent authority or collections. Use **Nuevo producto** and
choose a name. With no product folder, the host creates a private native
ODGI root in `~/.odgi-workspace/PRODUCT_ID`. To work on Foundation there,
change to that folder and run `odgi ui`. Global DGFs keep their own roots.

To discover an existing folder, authorize it at launch with
`odgi workspace --allow /path/to/catalog`. Repeat for other trusted folders.
Review filenames before selecting any. Discovery includes up to 500 small
Markdown, text and JSON files in the root and docs, governance, design, dgf,
ux, content, cases, case-studies, projects, initiatives or iniciativas directories
through four levels. Hidden directories and links are skipped. Check other
locations manually. A native marker requires matching local custody. A folder
without a marker stays untouched and gets a private companion root. An adopted
file stays a reference, even if its heading says approved. Changed files fail
their digest check. Preserve the original for review.

Use **General → Gobernanza** to link a reviewed Global DGF packet in reference
mode. Verify origin, exact revision, authority and destination independently
using [selective transfer](base-dgf.md#sharing-a-criterion). Adoption, mandates,
renewals, objections and decisions keep the existing CLI and Foundation contracts.
The host reads current records via Design Memory's native projection.
It never searches other Global or Product roots to fill gaps.

Choose **Nueva iniciativa**, parent and name. Type defaults to Other.
Intent and one initial text attachment are optional. Go to the Brief to
edit a field or use **Llevar al Brief** on a sent message. Keep observations,
hypotheses and approvals distinct. The status and humanApproval fields describe
the operator's records. They cannot establish acceptance. For an exception
log the rule and revision, difference, scope, reason, expiry and human
disposition. Keep the rule effective until the authorized decision exists.
A proposed lesson records the initiating Brief revision, scope limits,
counterevidence and next test locally. For promotion, review and redact first,
then use the destination's native memory and learning records with an explicit
memory link and a separate human decision.

Resuming a recovered initiative uses the latest reviewed Recovery artifact.
Earlier recovery messages and artifacts remain in the conversation history.
TypeScript and TSX may be inspected as text. Discovery associates them with
a case only when the original path identifies a case directory or an
operator explicitly grants the source to a named initiative.

## Reading and writing

[Experiencia](experience.md) opens the initiative’s preview and production
versions in another tab. Link a local or manual URL, or authorize read-only
deployment lookup for the initiative.

Activity lists artifacts and version counts. Select an artifact, compare to
the adjacent revision, select a passage and annotate it. Edit starts from the
latest text or its unfinished draft. Save appends a revision. Escape or Volver
returns to the conversation. Settings change review behavior and placement.
Use the separators with arrows or drag. On small screens the header switches
between areas. Draft saves are delayed briefly. Check Guardado before closing.
A stale write requires copying your text before reloading.

**Preparar contexto** selects bounded references for one message. Choose local use or review the assembled external input. A source
can insert a citation or selected passage. Attachments persist as private text
up to 200 KB. Open **Ajustes → Inteligencia** for
[native retrieval, local models and approved external providers](routing.md).
The native engine saves notes and handles scoped lookups. Use `--model NAME`
only for trusted local processing. Review privacy and context before sending.
Dictation
uses [the local Whisper configuration](interaction.md). Click the microphone
again to stop. Review the text and check any interrupted takes.

## Private storage and compatibility

Use one trusted operating system account. Loopback processes have access.
Never expose the port to a network. The server checks Host, Origin and JSON
requests, disables caching and renders source text inertly. There is no
multi-user authentication. Browser history and downloads need separate care.

Back up `~/.odgi-workspace`, `~/.odgi-local`, the bound roots and original
source revisions together. Plaintext workspace.json v1 holds selection,
conversation, layouts, draft ranges, Brief history, artifacts and annotations.
Writes use a lock, expected context version and atomic replacement. Voice
workers use separate private subdirectories. Installed native markers, DGF
files, earlier browser trials and Core 0.4 exchanges remain unchanged.
No automatic migration. An absent catalog starts empty. Unknown versions
are refused. Exported Brief JSON contains references and potentially private
prose. It grants no file access and cannot be imported as an approval.

## Explicit read-only links

The local operator can place an owner-only links.json beside workspace.json.
Keys are the exact native product ID then either product for local references
or the exact initiative ID for related material. Use the IDs in the exported
Brief. Each related grant is per source. Record the relationship and rights
before granting access. No browser request can set a filesystem root.
For example, with fictional placeholders replaced by verified values:

```json
{
  "catalog": {
    "initiative-id": [{
      "id": "sample",
      "scope": "related",
      "authority": "Garden archive",
      "status": "Observation only",
      "root": "/path/to/garden",
      "source": "docs/observation.md",
      "revision": "full SHA-256 of file bytes"
    }]
  }
}
```

An optional full commit ID selects a local Git blob at that revision. Omit it
for an ordinary small UTF-8 file. For reviewed JPEG images also set media to
image/jpeg. Only use trusted local repositories with available objects. No
automatic refresh to a branch tip. A digest mismatch refuses the read. Remove
the entry to revoke further reads and close prior views. Revocation cannot
erase earlier citations, downloads or copies. Reopen the context to see updated
metadata. Review changed product pins in Governance before revising the Brief.

## Discover and recover existing work

Choose **Descubrir iniciativas** under Iniciativas after adoption or whenever
you review the product. This explicit, local read uses no provider, remote
repository, background job or usage budget. Inspect coverage, evidence and
revisions before acting. In **General**, attach a text document, save an
artifact or use a selected product file. A fictional ROADMAP.md might contain

```md
## Rain garden
Goal: Keep water on site
Updated: 2026-07-04
Decision: Keep the trees
Pending: Check drainage
Status: Draft
```

Other documents and current product Memory or decision records can mark
a section with `Initiative: Rain garden` or `Iniciativa: Jardín`. Use
`Objetivo`, `Estado`, `Decisión`, `Pendiente` and `Fecha` for Spanish fields.
The parser also looks for named content folders, roadmap headings and
emphasized or checkbox entries. For a local issue or pull request export,
use an array of objects with number, title, body, updatedAt and url. An
explicit initiative field groups several records. A JSON document can also
hold an initiatives array of name, objective, status, decision and pending
strings. Review the export locally before attaching it.

A product grant in links.json can include an initiative name in the
`initiative` field, including for reviewed JPEG, PNG and WebP references.
For a local Git pin set `history` to true to examine up to five commit
subjects and dates at the authorized path and commit. The operator controls
that permission. A subject, date or checklist can be misleading. Consult
the named revision to check who decided what. Only visible product inputs
participate. Global records, sibling conversations and related grants stay
out of discovery.

- **Incorporar iniciativa** creates one local context with your chosen type
  and status. The Brief pins initial sources. No DGF collection changes.
- **Vincular** adds evidence to an existing initiative. Check the destination.
  Names are compared within a product, ignoring accents, case and punctuation.
  A matching name or prefix before a spaced dash offers continuation and
  linking. Review renames manually. Similar names can refer to distinct work.
- **Revisar más tarde** keeps an item visible. **Ignorar** moves it under
  **Vinculadas e ignoradas**, where you can restore it.
- **Releer versiones actuales** explicitly reads the same adopted paths
  again. Original pins stay fixed. Replace changed operator grants separately.
  Review **Hay cambios** and choose **Actualizar contexto** to append a
  read-only comparison in Activity. **Continuar** opens the existing thread.
  Changes to a shared file can affect multiple suggestions. An inaccessible
  source leaves earlier work in place.

Recovery keeps historical excerpts in private plaintext even after revocation.
A recovered context stays local for model routing, including manual requests.
You retain control over exports and copies. Discovery scans up to 100 inputs,
100 suggestions, 100 entries per JSON list and 200,000 characters per text.
Excerpts are selective. Missing dates remain unknown. Check original files
for ambiguous headings, decisions, omissions and conflicts. No suggestion
establishes approval, rights or release authority.
