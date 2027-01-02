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
