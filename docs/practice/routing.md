# Workspace intelligence v0.1

Start with the installed [Products and initiatives Workspace](initiatives.md).
**Nativo** uses ODGI's native engine. Save an idea, ask “¿Qué acordamos?” to
review current Memory and Brief records, or type “Abre el Brief”. Matching is
literal and scoped. Check authority and full revisions in the source view.
Native records can contain drafts, proposals and superseded judgments.
No provider, index, subscription or network service is required.

## Settings → Intelligence

Open **Ajustes → Inteligencia** and choose a provider. **Conectar** verifies
the service and discovers models in one step. **Verificar** checks the saved
connection and refreshes its catalog. The provider dialog reports rejected
credentials, insufficient permissions, unavailable services, catalog failures,
insufficient balance and temporary request limits separately. Listing a model
does not certify generation access, throughput or future capacity.

- **Ollama**. Open the Ollama app on the Workspace host. Settings automatically
  checks local [tags](https://docs.ollama.com/api/tags) and model details on
  127.0.0.1 port 11434. Choose **Conectar Ollama** to make the models eligible
  for routing. For another instance on that host, select its authorized address.
  The operator can authorize a fixed loopback port with
  `--ollama-origin http://127.0.0.1:PORT`. Remote instances are outside the
  local routing boundary. ODGI excludes remote tags, requires
  completion support and checks the digest again before [generation](https://docs.ollama.com/api/generate).
  No automatic downloads. Repeat `--model TAG` at startup to restrict discovery
  to trusted installed models and start in Automatic with local privacy. This
  opts into local processing of sent messages. Without the flag an empty
  installation starts in Native. Check the daemon's own logging and network
  configuration. The app cannot police another process.
- **OpenAI**. Use an [API key](https://developers.openai.com/api/docs/quickstart)
  with access to [models](https://developers.openai.com/api/reference/resources/models/methods/list)
  and [Responses](https://developers.openai.com/api/reference/resources/responses/methods/create).
  [API billing is separate from ChatGPT](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).
  No browser session or subscription login is used.
- **ChatGPT**. Choose **Continue with ChatGPT** in the ChatGPT provider dialog
  and consent in the OpenAI browser flow. The account catalog uses the issued
  session. Signing in to the provider does not change Workspace identity or
  authorize disclosure. See [using a ChatGPT plan](#using-a-chatgpt-plan).
- **Vercel AI Gateway**. Use a [Gateway API key](https://vercel.com/docs/ai-gateway/authentication-and-byok).
  Verification checks [available credit](https://vercel.com/docs/ai-gateway/observability-and-spend/usage)
  separately from the public [catalog](https://vercel.com/docs/ai-gateway/models-and-providers).
  This integration uses [Responses](https://vercel.com/docs/ai-gateway/sdks-and-apis)
  with an [OpenAI-only provider filter](https://vercel.com/docs/ai-gateway/models-and-providers/provider-options).
  Both Vercel and OpenAI are recipients. Check the team's routing, logging and
  retention rules before approval.

Enter a provider key in its masked field. ODGI stores connected keys in the
server user's macOS Keychain or Linux Secret Service (`secret-tool` with an
unlocked collection). Each Workspace uses its own entries. The browser clears
the field on submission or dismissal. The server rechecks enabled providers
when the Workspace opens after a restart. Verification sends catalog and
balance requests only. It uses no project content and starts no generation.

Use **Actualizar clave** to replace a key. A failed catalog or credential check
leaves a working connection in place. A verified replacement clears external
approvals for that provider because it may belong to a different account.
**Desconectar** clears those approvals, removes model selections and deletes
the Workspace-managed key. Existing operator-supplied environment and legacy
Keychain secrets can be checked using **Verificar clave existente** until the
Workspace manages or disconnects the provider. They remain under operator
custody. Keep credentials out of messages, documents and preferences.

The Workspace listens only on `127.0.0.1` and requires the exact loopback host
and origin for browser API calls. For another device, use the authenticated
SSH forward with a loopback bind on both devices. SSH encrypts the connection
between devices. Keep the Workspace off public proxies. Cloud provider calls
use HTTPS to fixed destinations. Ollama uses an explicitly trusted local service.

## Using a ChatGPT plan

The [official open-source integration](https://developers.openai.com/siwc/token-sharing-open-source)
registers ODGI with the selected ChatGPT account and workspace. Each ODGI host
keeps an opaque host ID. For another saved account or workspace, choose its
registration or add one. ODGI checks the identity, permissions and account
catalog before enabling the provider, and renews the active session through
OpenAI. The server user's Keychain or Secret Service protects the credentials.
OpenSSL verifies OpenAI's signed identity token on the server. Native and
other provider paths operate independently of this verifier.

Open the Workspace using its exact `http://127.0.0.1:PORT/` address. The browser
returns to `/auth/callback` on that same listener and port. For a self-hosted
ODGI instance, use the existing authenticated SSH forward with the same local
and server port. The callback travels over the existing encryption and the
server completes the exchange. Do not publish the Workspace listener or copy
credentials between browsers or computers.

ChatGPT manages eligibility and limits. Business Standard and Premium have
plan allowances for participating apps subject to workspace controls. Availability
for an OSS registration is determined by the selected account's grant and the
OpenAI service response. For Business, select the intended workspace. An
administrator can review **External access → Use ChatGPT plan**, the workspace
sharing limit and credit permissions. These are separate from API credits.
[OpenAI guidance for members and administrators](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites).

**Plan de ChatGPT** is the default external choice for **Automático**. For
daily work, select the intended Business workspace in the ChatGPT provider
dialog, then approve ChatGPT and set a daily allowance for the product and
initiative. ODGI uses the access that OpenAI grants to the selected workspace.
Manual selection shows ChatGPT and API models separately. For
ChatGPT, review the exact text and destination on every external send. Calls
use the [public Responses endpoint](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference)
with `store: false`, and require a completed stream before saving an answer.
The [preview service](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)
does not accept `max_output_tokens`. ODGI bounds the response it receives and
accepts. The provider may count additional usage. Daily attempt limits and
local privacy rules still apply.

The plan path uses included allowance or credits as already authorized in
ChatGPT. Its limits never switch the automatic route to API billing. Review
quota, credits and settings under [Administrar uso](https://chatgpt.com/settings/usage).
For billed API use, select the provider and model in **Manual**, or explicitly
set a single provider in **Consumo externo en selección automática**. That
choice stays in effect when its provider is unavailable. Older settings that
selected API without naming a provider resolve to **Solo local** for automatic
use until the operator chooses a destination. Existing destination approvals,
manual access and daily limits remain available.
Disconnect stops routing, revokes the renewable session where possible and
clears the local tokens. If revocation cannot be confirmed, disconnect from
ChatGPT settings. The saved registration can be used to sign in again.

## Which requests leave the device?

Product and initiative settings start at local only, zero external attempts.
In **Preferencias del producto** approve each destination, select ask or allow
and set a positive daily allowance. Repeat for the specific initiative.
The stricter privacy rule, intersection of approved destinations, shared product
allowance and smaller output ceiling apply. Each new initiative starts local.
General uses product settings directly. The composer changes mode for the
current conversation. Save the desired default separately for each scope.

- **Automático** checks Memory and navigation first. Rules handle clear
  requests. It prefers Ollama for simple local work and the chosen ChatGPT
  plan for external work when authorization permits. Only ambiguous requests
  of four or more words can invoke a local
  [structured classifier](https://docs.ollama.com/capabilities/structured-outputs)
  with up to 600 characters. Its suggestions cannot select an external route.
  Low confidence, invalid output or missing context leads to clarification.
- **Solo local** keeps native and local generation available. **Económico**
  excludes the highest tier and limits output to 512 tokens or less.
  **Avanzado** requests the highest tier. **Manual** chooses a verified
  model and optional effort within the same policy. Native lookups remain
  deterministic. Images need a textual description. Research works from
  supplied text with no browsing, tools or automatic attachment transfer.
- Use **Preparar contexto** to inspect the current selection. Each source,
  Brief excerpt, artifact revision or draft starts as a reference. Select local
  use or request review for the selected provider. Prior messages selected
  explicitly and native governance records stay local. The next send consumes
  the selection. References are resolved against current scoped digests.
  A changed selection requires a new review. The current message allows 6000
  characters, selected excerpts 10000 and the assembled prompt 12000.
- Follow-ups can include the preceding answer or a numbered point. Prior
  native, legacy and local replies remain on device. An external answer can
  return only to the same provider after review. Select a revision explicitly
  for comparison. Missing context prompts clarification. Local veto phrases
  are conservative bilingual heuristics. Set local policy for a hard boundary.
- Additional context, follow-ups and citations require a new preview even
  with automatic permission. The preview shows the exact input, destination,
  model and output ceiling. One release expires in five minutes. A new
  selection, policy or context revision invalidates the previous authorization.
  Closing keeps the human message. Approved standalone messages can skip
  the dialog. Responses uses `store: false`. Verify
  [provider retention](https://developers.openai.com/api/docs/guides/your-data)
  separately. Keep the port on loopback.

Select compatible models in the verified provider dialog. Choices persist at
Workspace level. The provider shows successful generation per model for the
current session separately from catalog verification.

**Modelos favoritos** stores five to ten preferences per Workspace. With
fewer than five distinct verified models, all available models can be saved.
Matching OpenAI model IDs from ChatGPT, OpenAI API and Vercel share one favorite
row and the designer chooses its provider. Local models keep their own
identity. Saved favorites sort to the top of **Manual** and can influence
automatic ranking within the authorized route and task profile. The other
eligible models remain available. A disconnected or missing favorite remains
visible in settings, without silently moving to another provider.

Each response shows the model, provider and consumption path in its collapsed
details. The path is Local, the ChatGPT plan or billed API. Expand it for
reasoning and reported usage when available. Hover or focus the help control
beside **Automático** to read its selection and privacy guidance.

## Reviewed Responses registry

The v1 registry in `odgi/models.json` separates text Responses compatibility,
effort profiles, standard prices and preference order. To override it, use a
reviewed copy with owner-only permissions and set `ODGI_MODEL_REGISTRY` to
its absolute path before starting the server. Reverify after changes. The file
is a complete replacement. An invalid file blocks external discovery. It cannot
add destinations, keys or permissions. New IDs need documented Responses
support, limits, a reviewed effort profile and a known price. Add them to the
desired ordered policy lists for automatic selection. Omit them from those
lists for manual use only. This is a trusted operator action.

| Direct model | Context | Max output | USD per million input / output | Responses effort |
| --- | ---: | ---: | --- | --- |
| [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | 1,050,000 | 128,000 | 0.10 / 0.50 | none through max |
| [gpt-6.1-terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | 1,050,000 | 128,000 | 1 / 5 | none through max |
| [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) | 1,050,000 | 128,000 | 2 / 10 | low through max |
| [gpt-6.3-astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) | 1,050,000 | 128,000 | 8 / 40 | low through max |
| [gpt-5.4-mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) | 400,000 | 128,000 | 0.75 / 4.50 | none through xhigh |
| [gpt-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) | 1,050,000 | 128,000 | 2.50 / 15 | none through xhigh |
| [gpt-5.5](https://developers.openai.com/api/docs/models/gpt-5.5) | 1,050,000 | 128,000 | 5 / 30 | none through xhigh |

Efforts in order are none, low, medium, high, xhigh and max. All listed models
accept text and images and generate text. Workspace sends text only, including
explicitly selected descriptions for visual analysis. Workspace input and output
limits remain much smaller than model limits. Rates cover short standard inputs.

Direct discovery uses account IDs. Gateway checks its own catalog for exact
`openai/` IDs, applies its published token prices when present and narrows
the allowed values to [Gateway reasoning options](https://vercel.com/docs/ai-gateway/models-and-providers/reasoning/openai)
when supplied. Only approved providers and selected models are eligible.
Unknown, unavailable and unpriced entries remain outside both selectors.

Simple automatic requests prefer local generation. Within compatible models
on the chosen route, favorites take precedence. Economy prefers Luna,
editorial work and described visuals prefer Terra, daily critique and governance
prefer Sol, and advanced or complex work prefers Astra. These priorities are
heuristics. Within one preference rank the lower tariff wins. The verified
provider dialog lets the operator restrict eligible models. If no eligible
external match exists, local assistance can still help. No retry or substitution
follows a failed send.

Expand a reply to inspect the route and reported input and output tokens.
Direct OpenAI estimates apply published standard rates to reported counts,
without discounts, taxes or account-specific charges. Gateway cost is unknown.
A daily UTC attempt cap and per-response output limit bound consumption.
An attempt is reserved before sending, including failures. Configure financial
controls separately with each provider. Reasoning can exhaust the output limit.

The owner-only `intelligence.json` beside the private catalog stores preferences,
counters and at most 200 operational events without prompts, replies or keys.
Local conversation history stays in workspace.json. A deliberate preference
note in Design Memory is local to that conversation and never changes policy.
The existing [Design Intelligence](intelligence.md), adviser and dictation
contracts remain separate. A suggestion cannot approve, adopt or publish.
