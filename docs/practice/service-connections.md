# Connect GitHub and Vercel for Experience

Open **Ajustes → GitHub y Vercel**. Connecting identifies the account and
authorizes resource discovery. **Verificar y elegir** lists the resources
available under that authorization. **Vincular** saves the selected resource
for the product or initiative shown at the top of the dialog. A product
selection appears as a starting choice when editing its initiatives. An
initiative begins querying its providers when it has its own binding and a path.

## GitHub

Choose **Conectar** and open the registration page. GitHub registers a private
GitHub App, with read access to Metadata, Contents and Pull requests. From the
dialog, open **Elegir repositorios en GitHub** and install the app on the
repositories you want available. Then choose **Autorizar cuenta**. GitHub
returns you to the Workspace after consent. Choose **Verificar y elegir** to
select a repository and, for an initiative, its branch, staging branch,
production branch or PR. The PR head must belong to the selected repository.
Provider selection only changes local Workspace settings.

The standard Workspace port keeps a stable browser return address. If the
operator changes the port or hostname used by the browser, update the GitHub
App callback to the exact address shown in Settings. A bound private repo
remains restricted to the account and installation that were verified.
Reconnecting under a different account requires reviewing the binding again.

## Vercel

Use a Vercel External Integration registration. The integration owner creates
it once in the [Vercel integration console](https://vercel.com/integrations/console)
and configures only **Project, Deployment and Integration Configuration**
permissions at **Read**. Enable short-lived access tokens. Use the exact
loopback return address shown in **Ajustes → GitHub y Vercel → Conectar**.
The registration belongs to the operator and can be used by this Workspace
without publishing an integration or deploying the Workspace.

Enter the integration slug, Client ID and Client secret once in Settings.
The external consent page lets you pick the owner or team and projects. Review
the requested access before authorizing. Workspace requires a short-lived
token with exactly those read scopes and an installation restricted to a list of
projects. **Verificar y elegir** lists authorized projects and reads deployment
metadata to verify a selection. For automatically associated GitHub
deployments the selected project must belong to the same repository. Where a
GitHub connection is absent, Vercel can also supply observed branch names
for matching deployments. A branch locator drawn from deployment metadata
can identify a deployed SHA. A GitHub branch or PR is needed to confirm the
change awaiting a new deployment.

If the operator has no Vercel integration registration yet, that setup and
approval happen in Vercel. The connection dialog accepts the registration
from the browser once it is available. Manual and local links can be used
immediately.

## Resume, reconnect and revoke

- Tokens and client secrets stay in the host operating system's credential
  store. Vercel access tokens use an expiring in-memory cache. On macOS the
  host uses the current account's Keychain, and on Linux it uses Secret
  Service. A locked or unavailable store prevents the connection.
- Provider consent opens in another tab. Return to the original conversation,
  then refresh the connection or the initiative. Reconnecting under another
  account or installation requires a new resource selection.
- **Quitar vínculo** withdraws the resource from the current scope.
  **Revocar conexión** withdraws the host credential across all scopes.
  GitHub gets a token revocation request. For Vercel, use **Gestionar permisos
  en el proveedor** to revoke the external installation. The host clears
  its credential and cached access token immediately.
- **Experiencia → Editar accesos** remains available throughout. Manual
  links take precedence. A restricted manual link can include a separate
  sign-in page on the same origin so reviewers can establish a session
  before following the exact route.

The [Experience contract](experience.md) describes how available versions
and the evidence of pending deployments are shown. Provider settings never
enter a Brief, an AI prompt or an exported design package.

Official references are the
[GitHub App manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest),
[GitHub App OAuth](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)
and [Vercel External Integrations](https://vercel.com/docs/integrations/create-integration/vercel-api-integrations).
