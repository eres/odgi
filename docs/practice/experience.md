# Initiative experience

Open an initiative and look for **Experiencia** in Activity. **Vista previa**
and **Producción** appear first. Staging, a pull request and its repository
appear when linked. Opening a version starts a separate browser tab. Use the
browser to return to the open conversation, draft and reading position.

## Set a route and link versions

Under **General → URL de producción**, enter the product's production base
URL. In the initiative's **Editar accesos**, enter the path of the experience,
including its initial slash. Use `/` to select the base explicitly. A product
base may include a path prefix. The initiative's path is appended to that
prefix. Clear **Mostrar producción del producto** for an initiative that
should only expose its own explicitly linked production URL, if any.

**Vincular vista previa** opens the same editor. Use the exact route URL for a
manual preview, production override, staging, PR or repository. A manual
preview can point to a locally running server. Its address works in the
network context of the browser. Mark **Requiere acceso** when the destination
has a login or another access requirement. The browser uses the
destination's existing sign-in. Add the same-origin sign-in page if the
exact route requires an existing browser session. Enter just a URL and, when known, the
revision. URLs exclude user information, queries and fragments. Do not put
tokens, signed paths, credentials or bypass secrets in URLs or revision
labels.

Without a preview, Activity explains the missing or unavailable reference and
offers the link editor. Production is a separate destination. An explicit
manual URL takes precedence and a separately identified deployment may
appear beside it. Provider status applies to the deployment evidence. Check
the actual page, route and content when evaluating a revision.

## Optional read-only providers

Use [Ajustes → GitHub y Vercel](service-connections.md) to connect accounts
and choose resources in the browser. Existing operator-managed installations
can still authorize lookups for an exact product and initiative with the file
`~/.odgi-workspace/experience-grants.json` with permissions `0600`. Get both
IDs from the exported Brief. Use the repository owner and name, the PR number
or preview branch, and the exact Vercel project ID and optional team ID.
GitHub credentials need read access to the private repository's Pull requests
and Contents. Vercel credentials need read access to the specified project.
Provide credentials to the Workspace process through
`ODGI_EXPERIENCE_GITHUB_TOKEN` and `ODGI_EXPERIENCE_VERCEL_TOKEN`. The host takes
these values before spawning workers. Leave GitHub unset for public
repository reads. Keep credentials in the operator's secret store.
The app reads the explicitly bound repository and Vercel project, with no
search across other products or initiatives.

This grant uses fictional values.

```json
{
  "product-id": {
    "initiative-id": {
      "repo": "example/garden",
      "pull": 42,
      "previewBranch": "case/reading",
      "stagingBranch": "staging",
      "productionBranch": "main",
      "project": "prj_example",
      "team": "team_example",
      "restricted": ["preview"]
    }
  }
}
```

Without a PR, `previewBranch` selects the GitHub branch tip. Specify
`productionBranch` for a PR merging into a branch other than `main`. A PR's
head must belong to the bound repo. When both branch and PR are supplied they
must agree. Use a different branch for staging, and optionally set
`stagingEnvironment` to the exact Vercel custom environment ID. GitHub-only
grants can supply the PR and repository links. Provider lookups for a page
need its path. To revoke access remove that initiative's entry, then refresh
or reopen its view. Provider-held links already opened in other tabs remain
subject to the destination's access controls.

The host refreshes on open and on **Actualizar experiencia**. It matches
Vercel deployments to the authorized project, repository, environment, branch
and full Git revision. The last ready deployment for a branch can remain
available while the intended change is queued, failed or unverified. The
state describes the revision shown with it. Access restrictions can apply to
a ready deployment. If access to provider metadata is denied, the panel marks
it as restricted. A response that conceals whether the reference exists
is shown as unavailable. The host does not probe arbitrary URLs or try to sign in on
the user's behalf. Provider history lookups are bounded to three pages of 30
deployments per branch and environment. Beyond that window a result may be
unverified.

For production, Workspace reads the project's active deployment pointer and
checks the target and ready state. For a merged PR it additionally verifies
that the live commit equals or contains the recorded merge commit. An exact
matching build can still be pending or failed, and a ready build awaiting
promotion is not proof that the change is live. The provider evidence
describes the project's deployment. A manually supplied production URL or
custom domain still needs a page-level check.

## Keep the evaluated revision

Use **Registrar revisión** beside the link after evaluating it. Workspace
stores the URL, revision and time in the private initiative history.
Automatically resolved links use the deployment's unique URL and full commit.
For manual links, supply a revision that identifies what you actually saw.
A reusable local URL can later serve different bytes. A recorded reference
preserves what was evaluated and does not archive the page. Check the
revision before reproducing a local evaluation. **Revisiones evaluadas**
shows the saved references after refresh and restart. Revoked provider grants
hide their provider references. History and manual settings stay in owner-only
Workspace custody, outside Brief export, provider prompts and the distributed
package. Recording an evaluation does not confer design approval.
