# Workspace routing review · proposed

These five candidate Experience Patterns apply to the Workspace product.
They await human judgment. No adopter's DGF gains criteria or decisions.
Use [P01–P05 and the acceptance criteria](../../docs/practice/workspace-design.md),
[authority and scope](../../docs/practice/authority-and-scope.md),
[the existing components and patterns](workspace-patterns.md) and
[the operational contract](../../docs/practice/routing.md).

| Situation | Intent, alternatives and candidate contract | Evidence and remaining question |
| --- | --- | --- |
| Provider onboarding | P01, P02, P05. Keep native work immediately available. Use optional Settings rows and keyboard dialogs. Open ChatGPT consent from the provider dialog and return to the current work. Keep connection scope, paid usage and disclosure approval separately visible. | [Credential incident](#design-memory--provider-onboarding) and [ChatGPT plan account](#design-memory--chatgpt-plan). Can a designer recover from denial without abandoning a draft? |
| Automatic selection | P01, P03. Prefer scoped native evidence and deterministic rules. Use the [selection and consumption pattern](intelligence-selection.md) for stable billing, favorites and collapsed response provenance. | See the bilingual trial below. Tier suitability for long critiques remains a hypothesis. |
| Manual override | P02, P05. Keep one composer selector. A dialog offers approved models and supported effort. Reset on context change. | Simulated denial and local generation passed. Observe recovery from choosing the wrong model. |
| External transmission | P02, P03. Apply the change-context and inspect-evidence patterns. Preview the exact message with a scoped, expiring, single-use ticket or use explicitly approved automatic release. | Test stale policy, cancellation and cross-scope denial. Human understanding of embedded excerpts is unmeasured. |
| Budget and availability | P04, P05. Retain the human draft as a message, reserve before exposure, choose local assistance or explain the limit. Keep automatic routing on the selected consumption path. | Simulate quota, interruption, authentication and timeouts. Review whether failure recovery interrupts writing or is mistaken for an invitation to pay. |

## Evaluation record

Run `PYTHONPATH=. python3 -B maintainers/design/routing-benchmark.py qwen3.5:9b`
only with that tag installed. The 30 synthetic labels preceded the trial.
A full pass through the model is for comparison only. The product skips clear
requests. The earlier [Memory evaluation](workspace-memory-evaluation.md)
tested context recovery and evidenced language and scope errors. It did not
establish classifier performance.

The single installed Qwen 3.5 9B Q4_K_M returned 30 valid structured responses,
19 correct. Rules initially matched 25. One false navigation triggered on
“abre” in the body of a summary request. Restricting navigation to commands
raised the same-set result to 26. This is a correction on known examples.
No held-out estimate or second local model was available.

Each score is correct predictions / all predictions of the category (precision).
Compare the numerator with the gold count for recall. A dash means no predictions.

| Category | Gold | Initial rules | Revised rules | Qwen |
| --- | ---: | ---: | ---: | ---: |
| Memory | 3 | 3/3 | 3/3 | 2/2 |
| Navigation | 2 | 2/3 | 2/2 | 1/1 |
| Classification | 2 | 1/1 | 1/1 | 2/6 |
| Summarization | 3 | 1/1 | 2/2 | 2/3 |
| Editorial | 3 | 2/2 | 2/2 | — |
| Translation | 2 | 2/2 | 2/2 | 2/4 |
| Design critique | 2 | 2/2 | 2/2 | — |
| Visual analysis | 2 | 2/2 | 2/2 | 2/4 |
| Research | 2 | 1/1 | 1/1 | 2/2 |
| Governance | 2 | 2/2 | 2/2 | — |
| Coding | 2 | 2/2 | 2/2 | 2/4 |
| Complex reasoning | 2 | 2/2 | 2/2 | 1/1 |
| Unknown | 3 | 3/7 | 3/7 | 3/3 |

Median rule latency was 0.050 ms. Median local classification including tag
verification was 1844 ms, first request 6174 ms. Ollama reported 2887 input
and 1637 output tokens in total and 5.61 GB resident by size_vram sampling.
This measures reported model allocation, not system peak memory or energy.
The four explicit privacy cases matched the local veto. All 30 stayed local.
Qwen mislabeled governance as classification and critique as visual analysis.
High confidence accompanied several errors. On the four non-unknown prompts
missed by revised rules, Qwen recovered three and misread an editorial follow-up
as translation.

**Design Learning candidate.** Use rules first. Ask Qwen only about substantial
ambiguous local messages. Keep a deterministic clarification path and never
use the score to grant permissions. A short prompt may lack a referent.
Review future misroutes with synthetic reproductions before proposing changes.
No automatic learning or policy edits. Verify live external access separately
under explicit authorization. The external transport tests use simulated data.

## Design Memory · provider onboarding

A designer had already registered an OpenAI API key manually on the macOS
Workspace host. Settings still said “Autenticación necesaria” and directed them
back to infrastructure setup. The deployed lookup read the generic password
successfully. An authenticated OpenAI `GET /v1/models` request using that item
returned HTTP `401` with `invalid_api_key`. The request sent no work content
and used no inference. This establishes upstream rejection of the registered
credential. The provider response does not establish whether the key was
revoked or otherwise invalidated. ODGI conflated missing credentials, a rejected
key and insufficient permissions under one state. [Original provider
implementation](https://github.com/eres/odgi/blob/4199a82/odgi/providers.py).

The alternatives were to correct the manual setup instructions, supply only a
key field, or let Settings verify and manage the whole connection. The last
option gives the designer a specific next action after failure and lets the
server retain the credential safely. The [routing contract](../../docs/practice/routing.md#settings--intelligence)
defines what verification checks and where to authorize transmission. The
existing rejected key still requires a valid replacement. It was retained
under operator custody and omitted from the evidence.

After the host restart, Firefox showed “Clave rechazada” with a protected
replacement field. The local Ollama catalog verified. The Workspace data and
settings files matched their pre-restart bytes. A disposable macOS Keychain
entry passed create, read, update and deletion. The [routing tests](../../test_routing.py)
exercise successful cloud onboarding with synthetic credentials and confirm
that the operation never generates or grants external disclosure.

## Design decision · infrastructure and creative work

> La complejidad de la infraestructura no debe trasladarse al diseñador. La experiencia debe facilitar el trabajo creativo sin exigir conocimientos técnicos innecesarios.

The Workspace owner gave this direction for the provider onboarding correction.
It applies [P01, P02 and P05](../../docs/practice/workspace-design.md#five-principles)
through [work with governance](../../docs/practice/workspace-design.md#work-with-governance),
the provider onboarding pattern above, the [keyboard dialog guidance](workspace-patterns.md#component-library-in-use)
and the [provider and routing contract](../../docs/practice/routing.md#settings--intelligence).

## Design Learning · provider onboarding

[Linked case](#design-memory--provider-onboarding) · [human direction](#design-decision--infrastructure-and-creative-work)

**Candidate lesson.** Credential recovery is more actionable when the product
uses one familiar Settings surface and tells the designer whether to check the
key, permissions, service, catalog or consumption limits. Show discovery and
approval for sending work as separate actions. This applies to optional tools
with service-side secrets and a usable native path during setup.

**Limits and next observation.** A locked host vault and an unavailable
provider account can still require help outside ODGI. A verbose diagnosis can
also slow recovery. Observe a designer recover a failed connection with their
own authorized account, then ask which action allows private work to leave the
host. Record help needed, misunderstood states and whether they resumed their
draft. Compare that observation with the [guidelines and minimum acceptance](../../docs/practice/workspace-design.md#minimum-acceptance)
before promoting the candidate to a general rule.

## Design Memory · ChatGPT plan

The owner asked for a provider that uses a designer's eligible ChatGPT plan
without manual key setup, keeps the existing providers, and respects the
designer's control over what leaves ODGI. The [onboarding incident](#design-memory--provider-onboarding)
showed how credential setup interrupted work. The official OSS flow can replace
that setup with account and workspace consent. ODGI keeps provider sign-in,
plan use and release of each work request separate.

The model selector and its preferences label the source of consumption. Keeping
the automatic choice of the ChatGPT plan after a quota error avoids an implicit
change to an API bill. The approved plan can include credits according to
ChatGPT's own member and workspace controls. The public preview does not accept
a provider-side output ceiling. ODGI applies a local receipt limit and explains
the boundary in each plan release. Account changes revoke old plan disclosure
approvals and do not release earlier answers from a different registration.

[Registration and session tests](../../test_chatgpt.py) use synthetic accounts.
[Routing tests](../../test_routing.py) check that authorization is single-use
and an exhausted plan does not reach a paid fallback, including after restart.
The [public service contract](../../docs/practice/routing.md#using-a-chatgpt-plan)
documents local and SSH-forwarded operation, administrative controls and limits.

In the private pilot, the owner completed OpenAI consent in Firefox on the
client laptop through the host's existing SSH forward. The active catalog
listed nine models and verified after restarting the host. Later, the host
replaced both tokens after the access token expired and verified the catalog
again without another sign-in. The first two separately authorized requests
contained only synthetic text. ODGI saved both human
messages and no model answer. The second request received HTTP 200. The
adapter rejected it at its strict media-type check before decoding any events.
We aligned the reader with the [OpenAI client](https://github.com/openai/openai-python/blob/main/src/openai/_streaming.py)
by requiring a valid event stream and terminal completion through the body.
Tests cover completion under a different media type and reject non-streamed
bodies. A separately authorized request after the correction reached terminal
completion with the expected synthetic answer using the plan route. This
establishes that connection, renewal and generation worked for this account.
The Business seat type remains unknown.

## Design Learning · ChatGPT plan

[Linked case](#design-memory--chatgpt-plan) · [Infrastructure decision](#design-decision--infrastructure-and-creative-work)

**Candidate lesson.** A designer who already has an eligible account can set up
assistance with the same browser interaction they use elsewhere. Separating
account consent from each work disclosure may reduce setup friction while
preserving P01, P02 and P05. Clear ownership of usage and the choice to stop
matter most when the account is restricted or its quota runs out.

**Limits and next observation.** Admin approval, an expired session and a
remote callback can still interrupt setup. Compare key setup and plan sign-in
with an eligible volunteer. Observe whether they can explain which account pays,
what text would leave the host, and how to resume in local mode after denial.
Check whether a user with Business permissions can recover without changing
the organization's policy. Keep the result separate from any approval to
expand the scope or revise a principle.
