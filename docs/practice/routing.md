# Workspace intelligence v0.1

Start with the installed [Products and initiatives Workspace](initiatives.md).
**Nativo** uses ODGI's native engine. Save an idea, ask “¿Qué acordamos?” to
review current Memory and Brief records, or type “Abre el Brief”. Matching is
literal and scoped. Check authority and full revisions in the source view.
Native records can contain drafts, proposals and superseded judgments.
No provider, index, subscription or network service is required.

## Settings → Intelligence

Open **Ajustes → Inteligencia**. Choose a provider, connect, verify, configure
preferences and choose **Listo**. Provider setup applies to this local Workspace.
Only verified compatible models are candidates. Verification checks the catalog,
not generation privileges, throughput or future capacity.

- **Ollama**. Install and trust a local service separately. Use **Detectar y
  verificar modelos**. ODGI checks local [tags](https://docs.ollama.com/api/tags)
  and model details on 127.0.0.1 port 11434. It excludes remote tags, requires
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
- **Vercel AI Gateway**. Use a [Gateway API key](https://vercel.com/docs/ai-gateway/authentication-and-byok).
  Verification checks [available credit](https://vercel.com/docs/ai-gateway/observability-and-spend/usage)
  separately from the public [catalog](https://vercel.com/docs/ai-gateway/models-and-providers).
  This integration uses [Responses](https://vercel.com/docs/ai-gateway/sdks-and-apis)
  with an [OpenAI-only provider filter](https://vercel.com/docs/ai-gateway/models-and-providers/provider-options).
  Both Vercel and OpenAI are recipients. Check the team's routing, logging and
  retention rules before approval.

On macOS create a generic password in Keychain Access on the server. Set the
item name to `ODGI` and the account to `OPENAI_API_KEY` or `AI_GATEWAY_API_KEY`.
Enter the key as the password. Allow local Keychain access when prompted.
Alternatively inject the corresponding environment variable at server startup
from a trusted secret manager. The host removes these variables before starting
subprocesses. Never paste credentials in messages, documents or preferences.
Disconnect removes routing approvals for the provider across this Workspace.
Remove or rotate the underlying secret separately. Reverify external providers
after a server restart, authentication failure or temporary error.

## Which requests leave the device?

Product and initiative settings start at local only, zero external attempts.
In **Preferencias del producto** approve each destination, select ask or allow
and set a positive daily allowance. Repeat for the specific initiative.
The stricter privacy rule, intersection of approved destinations, shared product
allowance and smaller output ceiling apply. Each new initiative starts local.
General uses product settings directly. The composer changes mode for the
current conversation. Save the desired default separately for each scope.

- **Automático** checks Memory and navigation first. Rules handle clear
  requests. Only ambiguous requests of four or more words can invoke a local
  [structured classifier](https://docs.ollama.com/capabilities/structured-outputs)
  with up to 600 characters. Its suggestions cannot select an external route.
  Low confidence, invalid output or missing context leads to clarification.
- **Solo local** keeps native and local generation available. **Económico**
  excludes the highest tier and limits output to 512 tokens or less.
  **Avanzado** requests the highest tier. **Manual** chooses a verified
  model and optional effort within the same policy. Native lookups remain
  deterministic. Images need a textual description. Research works from
  supplied text with no browsing, tools or automatic attachment transfer.
- Generation takes the current message, up to 6000 characters, including any
  context deliberately inserted into it. A short local follow-up can include
  up to 2000 characters of the preceding model reply in the same thread.
  External requests receive only the sent message. Use **Preparar contexto**
  to review and insert excerpts. Local-only phrases add a conservative veto.
  Use settings to enforce privacy in every language.
- Asking presents the exact text and destination with a single-use five-minute
  release. Closing keeps the saved human message. Automatic permission skips
  that dialog for approved destinations. Recheck rights before sending.
  Responses uses `store: false`. Verify [provider retention](https://developers.openai.com/api/docs/guides/your-data)
  independently. The trusted local account and loopback clients control this
  system. Do not expose the HTTP port.

The compatibility table intersects discovery with documented
[GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
and [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) text
models. Local generation costs zero API fees. For routine text, prefer the
lowest compatible tariff. For critique, governance, research and code, prefer
at least mini, and for complex reasoning prefer the full model. These tiers
are heuristics. A limited local reading can still help when an external tier
is unavailable. No retry or substitution follows a failed send.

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
