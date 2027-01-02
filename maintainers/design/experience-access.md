# Access to the initiative's work

The designer opens the version they need from Activity and returns to the same
thought. Experience belongs to the active initiative. View Preview and
Production first. Keep Staging, PR and repository nearby for checking how a
version came to exist. This pattern follows P01 and P05 by preserving the
conversation, and P02 and P03 by leaving access and evaluation with the
designer and identifying the actual evidence.

## Interaction rules

- Label the destination and indicate that it opens in another tab. Use the
  normal browser link with its standard keyboard and pointer behavior.
  Preserve the conversation, draft selection and reading scroll. A provider
  refresh changes only the experience section.
- If preview is missing, give its specific state and make the link editor
  discoverable. Production belongs in its own row. The editor works without
  a repository, CMS or deploy provider.
- Show the last ready link and separately identify an attempted newer
  revision. READY describes a build and may still require login. Record a
  review explicitly when the designer has checked the page.
- Limit the view to the active initiative, including through a slow refresh.
  Keep an old evaluation attached to its original destination and revision.
  Review within the same tab and page-level annotation are future work.

## Component contract

| Input or event | Result |
| --- | --- |
| Enter an initiative | Resolve that initiative's paths and manual destinations. Read only grants matching the active product's verified native identity and initiative ID. |
| Open or refresh | Fetch scoped GitHub and Vercel metadata on the host. Validate project, repository, branch, environment and full SHA. Ignore responses that belong to a previous initiative. |
| Provider unavailable | Keep manually configured access. Explain missing, unverified or restricted provider metadata. Show a ready URL only with a matching provider record. |
| PR merged | Check the active production deployment and compare its commit with the merge commit. If the comparison is unverified or the change is absent, label it accordingly. |
| Open a link | Use an external anchor with `noopener noreferrer`. Leave the conversation and review panes in place. |
| Record an evaluation | Save exact URL and revision plus source and time. Require a revision label for a manual URL without provenance. Sign-off stays a separate governance action. |
| Revoke a grant | A new read no longer returns its provider links or its provider history. Other initiatives and manually configured destinations keep their own references. |

The operator's [configuration and storage contract](../../docs/practice/experience.md)
describes the exact grant, supported environments and path resolution.

## Connect services from Settings

The provider onboarding pattern in [routing review](routing-review.md) puts the
account, state and next action in the dialog. The same sequence applies to
reviewing work. Connection presents provider consent before resource selection.
Verification establishes the selected scope. Saving the binding makes the
resource available for the current design work.

| Interaction guideline | Component contract |
| --- | --- |
| Preserve the working context through sign-in | Authorization opens a separate tab. The return callback validates a short-lived state and strips query parameters before restoring Settings. |
| Give the designer control of access | An account connection, a selected repository or project, and an initiative binding are distinct actions. A product binding is a suggested selection in an initiative. |
| Make access failure legible | Pending consent, permission denial, reconnect, local revocation and the provider management action each have a visible state. Manual links stay available. |
| Store credentials with the operator | The host uses the OS vault for secrets, requests only read access to design resources, and validates provider grants before using protected metadata. |
| Resume from reviewed evidence | Recovery supplies the latest reviewed revision and identifies it alongside pending decisions. An earlier recovery message remains historical. |
| Keep provenance stable | Sources remain references to the granted original at a stated revision. TypeScript is read as text. A protected manual link can expose a separate same-origin sign-in action. |

The [service setup and permission contract](../../docs/practice/service-connections.md)
describes the provider-specific registration and revocation steps.

## Synthetic evaluation

Firefox 157 exercised two invented initiatives, a local Workspace and
deterministic provider responses. An older ready preview opened in a separate
tab and returned a simulated 401 page, while the latest attempt displayed
failure. The draft text, backward selection, textarea scroll and conversation
scroll survived return. A reopened Workspace restored the draft, selection,
textarea scroll, active initiative and the earlier evaluated revision.
Refreshing after a revocation hid the linked deployment and its provider
history. Independently, a ready production-target build and a merged PR could
coexist with the previous production deployment serving traffic.

The executable exercise is [check-experience.cjs](../../check-experience.cjs).
[Provider contract tests](../../test_experience.py) cover mismatched identity,
restricted metadata, revision changes, promotion and a manual destination.
The Firefox workflow saves `experience-firefox.png` with fictional data.
This is a developer exercise. It did not measure comprehension, time to
resume with assistive technology or the visibility of any real page.
