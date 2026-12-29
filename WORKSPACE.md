# Open a local design workspace

Use a trusted local folder and a single custodian. After [installing ODGI](CLI.md),
open the folder you want to work in. On macOS, double-click the trusted checkout's
**Open-ODGI.command** and choose an existing folder or create one in the picker.
The launcher expects the default install path. An extracted ZIP may need
`chmod +x Open-ODGI.command`. If macOS blocks a downloaded launcher, use the
installed command from the project folder. Do not disable system protections.

```sh
odgi ui
```

A browser opens on this machine. The private link printed in the terminal works
until you stop the process with Control+C. Keep the terminal open. To restart,
run the same command in the same folder. Use `odgi ui --port 8765` for a fixed
port or `--no-open` to choose a browser yourself. Each restart needs its new
private link. Opening the address alone in another tab does not grant access.
Use one trusted tab without untrusted extensions. Never share the link or
forward the port. Close the tab and stop the server when done.

## Start with a question or a source

Choose **Start with an idea** for a blank note or **Investigate existing designs**
for Discovery. Preview creation before confirming. **Change route** keeps saved
work. **Open project** opens a separate tab for a trusted folder on macOS or
Linux with Zenity. Without a desktop picker, launch ODGI in that folder.
Keep the same private home and project folder to resume.

- **Browse project files** lists eligible names on demand. Pick references
  to keep originals in place. ODGI checks their hashes on refresh and reopen.
  Review a replacement when a file changes. Removing a reference leaves the
  original untouched.
- **Choose files**, **Open folder** or drop files to import private copies.
  The browser grants access to the selection. Use a small trusted folder.
  Browser copies cannot monitor originals or verify their filesystem ancestry.
  Select a file again to replace its snapshot. Use Choose files if directory
  selection is unavailable.
- Review the matching filename rule, adjust the category and record an
  observation, interpretation or open question. Save after inspection.
  **Save research notes** exports a separate private reading copy with names,
  hashes and notes. Treat it as sensitive. Review [the design](DESIGN-REVIEW.md).

Project browsing skips hidden entries, links, common credentials, dependencies
and generated folders. Filtering is heuristic. Inspect material for sensitive
content. Only select documents you have permission to use. Limits are 6 MiB
per file, 30 per batch, 80 files and 12 MiB total per project. Text previews
show up to 12,000 characters of UTF-8 Markdown, TXT, JSON or CSV. PNG and JPEG
are visual only. PDF shows page markers or a first-page image with a locally
installed pdftoppm. There is no OCR. Use trusted files and an updated renderer.

**Ask about sources** starts with up to five selections. Edit the excerpts
and notes, then inspect the model, destination and exact request. Only
Send once authorizes the request. A cancellation after sending cannot recall
data. No adviser is required. A suggestion never approves a principle.

## Advanced walkthrough for existing projects

1. **Start with a folder you own.** Write a purpose, choose a short lowercase
   ID and preview setup. Keep starter documents or enter existing relative
   Markdown paths, one per line. Read what will be created before applying.
   ODGI keeps existing text, never stages files and can resume an interrupted
   setup. Use the original CLI plan for non-Markdown layouts.
2. **Write in your own words.** In Governance, edit a principle or map an existing
   file. Select New proposal, describe a change and alternatives, choose a
   document and name the proposal. No model runs when you write.
3. **Look at the product.** Attach a local observation to the proposal. Configure
   one independent file check in Evidence & history. Refresh after editing in
   another tool. A changed attachment needs inspection and reattachment.
   A successful check cannot settle a concern about harm or consent.
4. **Question a proposal.** Raise an objection using only safe details. This
   pauses confirmation, advice and disclosure throughout this project. Any
   independent reviewer must be verified outside the app. A disposition records
   their review of every concern on that decision. Only the authorized person
   may confirm separately. See [renewal after changes](CLI.md#renewing-independent-review).
5. **Invite advice only if useful.** Select a scripted example or configure an
   installed Ollama model. Inspect destination and request. Stop before sending
   if you cannot verify consent, costs and non-retention. Cancelling refuses
   a pending reply locally. It cannot recall a question or guarantee that
   processing stopped. Discard the reply or revise in your own words.
   [Adviser limits](ADVISERS.md)
6. **Carry a reason forward.** Exchange previews one confirmed choice and
   rationale. Verify all fields in the exact snapshot before downloading.
   Deliver the file yourself and verify its digest with the recipient through
   a separate trusted channel. Import and Read again require the same file
   and current permission. Record withdrawal on the receiving project to block
   the whole lineage here. No remote copy is deleted. Follow [recovery](CLI.md)
   for a missing parent or an interrupted download. The private Markdown journal
   includes sensitive details and is unsuitable for selective exchange.

## What stays local

Settings shows the folder and private state file. Preserve both together. Use
Refresh for changes from the CLI. Markdown editing also checks the current file
every four seconds while visible and again on save. Copy your draft before
refreshing. Use small, owned, ordinary UTF-8 files up to 256 KiB. Keep hidden
paths, symlinks, hard links, special permissions and metadata-rich documents in
your usual tools. Atomic replacement does not preserve custom ACLs, extended
attributes or an external writer racing the last comparison. Avoid simultaneous
edits. No automatic backups, unsaved draft recovery, identity service, remote
sync or enforcement outside ODGI. Browser history, terminal logs, clipboard,
downloads and backups may retain material. Anyone controlling this account
can act as its operator. Keep real sensitive work away from agents.

## Developer reproduction

With Python 3.9+, run `python3 -B test_ui.py`, `python3 -B test_renewal.py`
and the [existing checks](MISSION.md#reproduce-the-acceptance-checks).
With Node, Playwright and Chromium already installed, run `node check-ui.cjs`.
Set CAPTURE_DIR to an existing private output folder to capture the original
fictional lettering workshop. The script installs the zipapp in a temporary
home. No model, package manager, service credential or study data is needed.
[Case study and accessibility notes](SELF-GOVERNANCE.md)

## Foundation candidate · three minutes on a Mac

In a trusted checkout of the candidate, with Python 3.9 or later, paste these
lines in Terminal. They install a separate copy, leaving your usual command
and projects untouched.

```sh
trial="$(mktemp -d)" && python3 -B install.py "$trial/odgi" &&
mkdir "$trial/tools" && cd "$trial/tools" && "$trial/odgi" ui
```

1. Choose **Start with an idea**. Preview the local record, create the project
   and write “Neighbors should find a ladder even on loan.” Save for later or
   skip prompts. Returning to an earlier question lets you edit its note.
2. Try “Keep active tools discoverable” for the promise, “Catalog” for scope,
   “People plan repairs ahead” for the reason and “Can I find the last ladder
   when borrowed?” for the check. Review the file preview. Creating a proposal
   keeps it open. Use **Review & confirm** only if authorized. A guideline
   such as “Label borrowed tools” needs its own decision.
3. Stop with Control+C and run `"$trial/odgi" ui` in the same folder and shell.
   Try **Evaluate a change**. Compare hiding a borrowed ladder with the
   confirmed principle. Inspect the evidence and raise a concern if needed.

For lasting work use a persistent folder you own. Each folder has its own
practice. Open another with the same executable from that folder. The full
workspace and original setup are available via Menu and Advanced setup.
Discovery, Inheritance and Evaluation offer manual guide exercises and links
to real tools. There is no automated audit or inheritance.

Notes save on explicit save or continue. Skip leaves an existing answer alone.
Deferring or rejecting records the working draft only. Proposals create new
Markdown files, including the notes shown in their previews. Keep sensitive
content out of them. Interrupted writes can leave an unlinked proposal file.
Inspect it before retrying. A fresh proposal uses a new path. Earlier decisions
remain separate, with no automatic revocation or conflict resolution. A CLI
revision reopens its decision. Restore changed sources before relying on them.
The private reading copy includes original intent, draft, status, evidence
fingerprints and journal. It stays readable without ODGI. Treat it as a dated,
sensitive snapshot and verify current authority separately.

Reproduce with `python3 -B test_foundation.py` and `node check-ui.cjs`.
An additional simulation, `node check-foundation.cjs`, needs jsdom 29 and unzip.
Only the optional public PR browser job installs a test dependency. No live
provider or participant is needed. The exercise has no human validation.

**Compatibility.** Use a disposable project for this trial. Creating the first
Foundation proposal requires an explicit project upgrade. Custody versions
3 and 4 preserve standard and renewed-review policies respectively. Older
commands cannot enforce dependent approvals and will refuse upgraded projects.
Opening an existing project or saving notes alone leaves its version unchanged.
Back up both project and private custody before opting in. Use the candidate
executable for CLI work in the upgraded folder. Core exchange stays at 0.4.
