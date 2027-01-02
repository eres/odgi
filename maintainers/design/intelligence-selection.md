# Experience Pattern · Intelligence Selection & Consumption Governance v0.1

This pattern governs ODGI's Workspace. It applies
[P01, P02, P03 and P05](../../docs/practice/workspace-design.md#five-principles)
to choosing intelligence for daily design work. It extends the
[provider onboarding, automatic selection and budget patterns](routing-review.md).
The [routing contract](../../docs/practice/routing.md) remains the operational reference.

| Situation | Expected behavior |
| --- | --- |
| Continue daily design work | Start with native recognition and local privacy. For authorized work that needs external intelligence, prefer the linked ChatGPT plan. The designer can select an eligible Business workspace in the existing account dialog. |
| Classify, retrieve or protect context | Native Memory and navigation resolve directly. Ollama helps with local tasks and ambiguous classification. The existing scope, privacy veto and context review control disclosure. |
| Explore an API alternative | Choose OpenAI API or Vercel explicitly, per send in Manual or as the single automatic external route in preferences. A failed, exhausted or unavailable route leaves the work in the Workspace and preserves the choice of payer. |
| Reuse model preferences | Save five to ten favorites, or all available models when fewer than five are verified. Group matching cloud slugs under one row with an explicit provider choice. Keep the original provider binding if a catalog becomes unavailable. |
| Understand an answer | Show the model name, provider and consumption path in the existing collapsed response details. Keep token counts, reasoning and cost evidence in the expanded view. |

## Component contracts

- The existing **Automático** selector has a keyboard-focusable help control
  with a description linked to the selector. The tooltip reads “DGF selecciona
  el modelo adecuado para tu tarea, respetando tus preferencias de privacidad
  y consumo”. Hover, focus and touch can reveal it. Escape dismisses it. The
  layout and focus remain where the designer left them.
- The favorites editor presents one checkbox per model identity. When more
  than one provider offers that identity, the same row presents a provider
  selector. Server validation checks count, uniqueness, availability and the
  settings revision. Favorites rank only models that are already eligible.
  A favorite never adds a disclosure approval or changes consumption.
- The composer identifies the configured external route when the scope
  allows it. The external preview and response details identify the actual
  route. A stale settings revision or changed route requires a fresh review
  before an external send. Historic responses use their recorded provider
  when the consumption label can be recovered.
- The former aggregate API setting resolves to local for automatic use.
  The designer can explicitly select one account. The server never
  substitutes another external provider when the chosen path fails.

## Design Memory · intelligence selection and consumption

**Human direction.** Prioritize ChatGPT Business for authorized day-to-day
external work. Use native intelligence and Ollama for local work, classification
and privacy. Keep billed providers explicit and keep the selected consumption
path stable. Offer a manageable favorites list of five to ten models and make
the actual model, provider and consumption visible on each response.

**Rationale.** Choosing a model should support design work while keeping the
designer in control of disclosure and consumption. The same model slug can
be offered by different providers with different terms and costs. Model
preference and approval for a provider therefore have separate authority.
This continues the [infrastructure decision](routing-review.md#design-decision--infrastructure-and-creative-work)
and the [ChatGPT plan case](routing-review.md#design-memory--chatgpt-plan).

## Evaluation boundary

Check native work, local privacy, default ChatGPT selection where authorized,
explicit API use, failure without paid fallback, duplicate catalog entries,
favorite persistence, tooltip keyboard access and response provenance.
A verified ChatGPT session establishes access for that registration. Test
Business seat eligibility with the intended accounts and administrator policy.

Firefox on the installed Mac mini verified the live ChatGPT and Ollama
catalogs, the keyboard tooltip, the favorites dialog and the route label on a
previously authorized synthetic response. This check used no new generation.
A disposable Firefox session with simulated services verified paired model
names, one favorite row across the three cloud routes, favorite persistence
after restart, a plan preview and a manual billed response. The routing tests
cover a blocked plan, a stale billing choice and the legacy aggregate setting.
