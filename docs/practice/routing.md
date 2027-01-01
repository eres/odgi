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
Workspace level. Catalog verification is separate from a successful generation,
which is reported per model for the current session. Reverify after restarting.
The compatibility table intersects discovery with documented
[GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini),
[GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) and
[GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5) text
models. The same subset with an openai/ prefix applies to Gateway. Local generation costs zero API fees. For routine text, prefer the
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
