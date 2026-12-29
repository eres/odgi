# ODGI CLI · local handbook

For named frameworks, revision history, evidence and selective adoption, see the [Base DGF v0.1 guide](docs/practice/base-dgf.md). Run `odgi --json dgf schema` from an initialized project to discover the fields.

From a trusted download of eres/odgi, extract the ZIP first. Use Python 3.9+
on macOS or Linux with a local filesystem. Install once, including offline.

```sh
python3 -B package.py
mkdir -p "$HOME/.local/bin"
python3 -B install.py "$HOME/.local/bin/odgi"
export PATH="$HOME/.local/bin:$PATH"
odgi --version
odgi --help
```

The installer requires a new destination. To upgrade, build at a different path,
test it first and keep the old version and state backup together. Use a trusted
Python and PATH. No service, dependency download or provider is involved.
The zipapp includes its own source, license and notice. Bicycle's separate
`python3 -B cli.py` test driver stays in the distribution.

## Walk one fictional decision

Run at the project root. Use a fresh directory for this exercise. Project and
decision identifiers start with a lowercase ASCII letter or digit, then lowercase
letters, digits, dot, underscore or hyphen, up to 80 characters total.

```sh
mkdir canal && cd canal
echo 'People can browse anonymously.' > Principle.md
odgi create canal
odgi decision add door Principle.md "Open the catalogue" "Visitors need no account"
odgi check --set access public
echo sign-in > access
odgi check
echo public > access
odgi check
odgi evidence add door access
odgi decision challenge door "Check the thumbnail permissions"
odgi status
odgi decision show door
```

First the check lacks evidence (exit 5). Then it detects a sign-in wall (4).
Finally it passes (0). You supply the observation. Replace these echo commands
with an independent test of your own product. The built-in check compares the
file to exact UTF-8 text with an optional final LF. One rule applies across the
project. Reconfigure with --set. It cannot tell whether the observer is honest.
No executable or shell command is loaded from your project.

Inspect all pending objections, the files and the revision in show. In this
fiction only, assume an independent human outside the decision and its authority
verified repairs, current mandate and consent for every objection. In actual use,
stop here until that has happened. The following shell helper copies the revision
for the exercise. For real confirmations paste the **reviewed** revision explicitly.

```sh
revision() { odgi --json decision show door | python3 -c 'import json,sys; print(json.load(sys.stdin)["revision"])'; }
odgi decision resolve door "Independent review cleared the thumbnails" --reviewed --at "$(revision)"
odgi decision show door
odgi decision commit door --confirm --at "$(revision)"
odgi decision list
odgi history --markdown
```

Resolve leaves the choice open. Confirm only after reviewing evidence or a value
basis, alternatives and your responsibility. Any hold blocks confirmation and
export project-wide to prevent a renamed choice bypassing review. Challenge even after commitment. Use `odgi decision revise door "Choice" "Reason"`
to reopen and keep all holds. Reattach evidence after changes. Revisions cover
observed file bytes and the journal sequence. Stop concurrent edits during review.
Check results describe the current product independently of historical decisions.

## One authorized handoff

```sh
odgi export door map study
```

Preview shows exactly one historical choice and reason, source, scope, audience,
purpose and standing. No evidence, file paths, roles or objections are attached.
Only proceed after separately verifying identity, rights to every field and derivative,
standing, consent, safe disclosure, dependencies and current withdrawals. The operator
must repeat these checks each time. --authorize is that explicit assertion for exact
bytes. A SHA-256 digest identifies the bytes and supplies no rights or identity.
Use an unused destination in a private directory. Redirection itself creates files.

```sh
# Replace HASH with the authorize value after inspecting the preview
(umask 077; set -C; odgi export door map study --authorize HASH > ../canal.json)
cd ..
mkdir map && cd map
odgi create map
cp ../canal.json .
odgi validate canal.json
odgi import canal.json canal study --authorize HASH
odgi read canal.json canal study --authorize HASH
odgi status
```

Verify the digest independently with the sender over a trusted channel. Validate
only checks wire format. Import retains history separately and requires prior parents
in order. Read uses the same file and fresh authorization. Withhold authorization
after any known withdrawal. Record a known withdrawal on the receiver with
`odgi withdraw canal.json canal study --sha256 HASH`. This blocks the entire
received release scope including descendants, even with old authorization.
Handle other dependent scopes separately. There is no automatic revocation service. Conflicts
suspend the lineage. Preserve it for separate review. Never splice or reset it.
An exported file, prior display or terminal log cannot be recalled.

A write error (exit 6) may leave an allocated snapshot that never reached the recipient.
Keep the error and ask which parent is missing. If still safe to share, preview
`odgi export door map study --snapshot 1` (use the missing ID), verify the
historical standing and clearance again, then repeat with --authorize and that
preview's digest. Import parents in order and retry the interrupted handoff.
Never reissue if old contents would be misleading or unsafe.

## Trust, recovery and removal

Use one trusted human custodian on an exclusive POSIX account. That person records
participants' concerns and outside dispositions after checking them in person or
through an independently trusted channel. Account ownership and private filesystem
permissions are the technical boundary. No role string or Markdown edit grants
authority. Any process with this account could impersonate it. Do not give an agent
shell access to that account. Avoid secrets in shell arguments, terminal output,
history and documents. Use small regular files in a trusted folder without symlinks.

`odgi doctor` identifies private custody in ~/.odgi-local. Back up that directory
securely together with the original project, including .odgi/project.json. The
marker carries a public identifier only. Keep private state outside repositories.
A lock serializes cooperating commands. Replacement writes a synced complete file.
After interruption inspect status and history before retrying. A refusal (3) or
storage error (6) requires checking paths, account, ownership and matching backups.
Usage errors exit 2. Interrupt exits 130. Use --json before a command for compact
output. A successful authorized export writes only raw bytes.

Binding includes directory identity. Moving or cloning a project does not transfer
custody. Restore verified current files in place with no concurrent commands.
If identity or recency is uncertain, suspend use and reconstruct obligations through
human review. Checksums detect accidental damage. Rollback, a dishonest account,
aliases of a decision, loss of both anchors or independent copies cannot be detected
reliably. Never reset a dispute by starting a replacement.

Before removal, save `odgi history --markdown` privately at an unused location.
Check it includes the reasoning and unresolved objections. Keep your documents,
evidence, journal and backups under your own retention policy. Remove the installed
executable. Keep the small marker and custody records until safe retirement.

### Verify a portable installation

From a trusted checkout, choose unused paths for the archive, extraction and
executable. Compare the printed digest with your own trusted record. The local
inventory detects changes to listed files. It cannot authenticate the publisher.

```sh
python3 -B package.py ../kit.zip
python3 -m zipfile -e ../kit.zip ../kit
(cd ../kit && python3 -B package.py && python3 -B install.py "$HOME/.local/bin/odgi")
(cd "$HOME" && odgi --version && odgi --help)
```

Open a new login shell and check `command -v odgi` and `python3 -V`.
If needed add the PATH line above to your shell profile once. The launcher
uses the Python on that PATH. Keep the installation outside project folders.

### Renewing independent review

The default keeps earlier behavior. A new revision check alone lets a changed
proposal proceed after a prior dispute was resolved. To permanently opt one
project into stricter checks, back it up and run
`odgi review-policy --require-renewal`. This upgrades private custody to v2.
Older clients will refuse the project. Inspect with `odgi review-policy`.
There is no downgrade or instruction to roll back history.

After any resolution the host compares the latest independent review with the
current choice, rationale, principle path and bytes, evidence paths, recorded
and current digests and product rule, finding and sample. A mismatch or a
legacy resolution without that basis blocks confirmation and export throughout
the project to avoid a bypass via a second ID. Strict dispositions also require
current files and a passing or unconfigured product check. Inspect `odgi decision show ID`. After fresh outside review, record
`odgi decision renew ID "Disposition" --reviewed --at REVISION`.
Resolve active objections first. Recheck changed attachments before review.
A new disposition preserves earlier events and cannot confirm a proposal.
The historical standing of a decided item remains visible.

Exact restoration matches the reviewed bytes. Changes between samples,
unrecognized aliases after a successful review and an operator's false assertions are
outside this check. An actual unresolved objection still pauses confirmation,
advice and export across the whole project, even for unrelated work.
