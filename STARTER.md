# Bring your own practice

[Install the CLI](CLI.md) and enter the exact project folder you own.
Run `odgi init` for prompts. Press Enter to accept a suggested name or question,
type - to skip a document, and type yes only after reading the plan. Other answers
at confirmation cancel. Ctrl+C before confirmation leaves no setup files.

For a repeatable start, try these from an empty folder.

```sh
odgi init --name studio --dry-run
odgi init --name studio --yes
odgi status
```

Open the Markdown files in your editor. Replace questions with your own promises,
interaction rules and component behaviors. Record who decides, how people can
object safely, how outside reviewers verify repairs, and where you keep evidence.
Use generic responsibilities in shared documents. Keep sensitive accounts and
adviser credentials elsewhere. Writing an adviser's name enables nothing.
Your custodian verifies people and consent separately as described in [CLI trust](CLI.md#trust-recovery-and-removal).

## Start with different documents

From the distribution, in a fresh terminal where odgi is on PATH, try one example.

```sh
SOURCE="$PWD"
mkdir ../my-archive
cd ../my-archive
odgi init --config - --dry-run < "$SOURCE/examples/archive.json"
odgi init --config - --yes < "$SOURCE/examples/archive.json"
odgi decision add door Principle.md "Keep browsing open" "People need no account"
```

- [Archive](examples/archive.json) starts from a visitor journey with a check.
- [Night walk](examples/walk.json) uses field notes, a Unicode path and a neighbourhood circle.
- [Weaving workshop](examples/workshop.json) requires your existing House rules.md.

Copy and edit the JSON. The documents object maps any relative filename to initial
text, or null to require an existing file. Existing contents always win. An empty
object selects no templates. For one combined handbook use just one entry. The
optional check pair describes a local observation file and expected result.
Use `odgi init --config plan.json` with a project-relative file for confirmation.
Use --config - with redirected standard input for a plan kept outside the project.
Preview may print document text. Use only shareable templates. Plans do not execute.

Setup reports the nearest Git marker and never stages, commits, pushes or calls a
service. Nested projects have separate custody. Review new files before tracking
any of them. The local .odgi/project.json marker and private state are required.
The document layout is optional. Use `odgi create studio` for a bare workflow.

If interrupted after consent, repeat the same plan. Bare odgi init retrieves the stored plan for review. Until ready, operations refuse.
Existing edits survive. A completed rerun preserves deletions and changed check settings.
Keep the original plan for recovery. A different plan is refused. Edit documents
normally and link new files directly with decision add. No migration is required.
Save a private journal before uninstalling as described in [the handbook](CLI.md).

### Practice with an existing document

The fictional [lettering studio](examples/studio.json) already has a
`Practice.md` file. Create it with your own principle, preview the plan as above
and apply it. Edit the generated purpose, repeat the same setup and check
that your edit remains. Keep the observation separate. Only record a passing
result after actually reaching both drafts by keyboard. Templates and written
roles are proposals until reviewed. Custody retains the original setup text.
