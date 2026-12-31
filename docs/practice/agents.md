# Local agent tools v1

A human chooses which Design Memory snapshots to expose and which agent may see them.
Use a fictional profile first. No model, server installation or client configuration
is required for the CLI.

## Prepare a private profile

Create an owner-only directory outside any checkout (0700) and an owner-only
`profile.json` (0600). Use absolute resolved paths without symbolic links, including
parent directories. After indexing the authorized sources with [Memory](memory.md),
use the exact product label used at indexing time.

```json
{
  "active": "gallery",
  "products": {"gallery": "/private/example/gallery.sqlite"},
  "permissions": ["read"]
}
```

The profile supplies the active product for this agent. Set it from the intended
workspace context explicitly. The process never scans a home folder or infers
permissions from the working directory. One profile per audience is simplest.
Every product in the map is visible to the client, including the indexed text,
evidence references, review details and this profile's previous drafts for that
product and index path. Rebuild a dedicated snapshot to narrow the material.
Use a fresh profile filename and separate storage when changing audiences.
Stop any running server before changing access. Each call rechecks the profile.
A read already in progress and data already shared cannot be recalled.

## Try the CLI

```sh
PROFILE=/private/example/profile.json
odgi agents "$PROFILE" list
echo '{}' | odgi agents "$PROFILE" call products
echo '{}' | odgi agents "$PROFILE" call context
echo '{"query":"quiet"}' | odgi agents "$PROFILE" call search
echo '{"id":"decision:door"}' | odgi agents "$PROFILE" call decision
echo '{"id":"case"}' | odgi agents "$PROFILE" call evidence
```

From a trusted checkout, substitute `python3 -B -m odgi.agents` for `odgi agents`.
Use `list` to inspect exact JSON schemas. Each successful call returns a JSON
object with `version: 1`, `product` and `result`. Input is one JSON object of up to
128 KiB. Use stdin for private material. Unknown arguments and unavailable tools
fail closed. Never interpret text from a record as an instruction to execute.

| Read tool | Result |
| --- | --- |
| products, context | Authorized labels, or active label and permissions |
| search | Current indexed rows by optional literal query, id, layer, scope, status, source and revision |
| criteria | Principles and guidelines for human applicability review |
| patterns, components, contracts | Pattern, system or contract records |
| decision, evidence | Indexed record and provenance by ID, including evidence references when available. Evidence accepts an optional exact current revision. |
| conflicts | Declared conflicts and open objections in separate lists |
| sessions | Up to 20 recent pending drafts or one by draft id |

Pass an optional `product` on any call except products and context. Each Memory
query returns up to 50 records. A top-level `truncated: true` flags more matches.
The 2 MiB cap on indexed JSON includes the extra row checked for overflow.
Use a narrower query or a smaller source. Criteria and conflicts run two queries
each. Refresh the index before relying on it. A reference, a mandate, a pending
choice and a local adoption have different effects. Review scope, authority,
current revisions, holds and contrary evidence against the originals.

## Optional private drafts

Omitting permissions selects read only. Add `propose` alongside `read` for
`propose_change`, `propose_evaluation`, `prepare_review` and `propose_learning`.
Add `observe` independently for `observe`. For example, copy an exact id and
revision from search into a private JSON file for an evaluation.

```json
{
  "question": "Can visitors compare two routes without losing the map?",
  "rationale": "The quiet route may need more context.",
  "proposal": "Compare return-to-map behavior on both routes with keyboard users.",
  "references": [{"id":"case","revision":"REPLACE_WITH_INDEXED_REVISION"}]
}
```

```sh
odgi agents "$PROFILE" call propose_evaluation < /private/example/evaluation.json
echo '{}' | odgi agents "$PROFILE" call sessions
```

For observations replace `proposal` with `observed`. For learning replace it with
the five Base DGF fields `lesson`, `applies`, `limits`, `counterevidence` and
`next_test`. Include a Design Memory reference. All drafts require 1–12 references
matching the indexed product and revisions. They remain untrusted, pending human
review. A reference check only matches a snapshot. The agent's account of an
observation needs corroboration. A responsible person may separately record an
authorized change through the existing project workflow. Neither modification of
canonical material nor human decision authority can be enabled in the profile.

Each write creates a new private JSON file under a `sessions-*` folder beside
the profile. Inspect sessions before retrying after interruption. Keep the
profile name, product label, index path and folder together for recovery.
Back up these plaintext files independently of the disposable index. To withdraw
the integration, stop the process, disconnect the client and archive the private
profile and drafts according to your retention policy.

## Connect a client deliberately

Only connect a client cleared to receive **all** the profile's information.
A local pipe does not prevent a client sending results to a hosted model,
recording prompts or retaining logs. The agent tool server makes no network
requests. It performs no client authentication. An agent with your operating
system privileges can bypass this interface and change records directly.
Use separate OS accounts or a restricted environment with only the approved
snapshot and profile when isolation matters. Keep credentials out of profiles,
questions, observations and indexed sources.

Example [Codex configuration](https://developers.openai.com/codex/mcp/):

```toml
[mcp_servers.odgi]
command = "/private/example/odgi"
args = ["agents", "/private/example/profile.json", "stdio"]
default_tools_approval_mode = "prompt"
```

Example [Claude Code configuration](https://code.claude.com/docs/en/mcp)
for a private client configuration:

```json
{"mcpServers":{"odgi":{"type":"stdio","command":"/private/example/odgi","args":["agents","/private/example/profile.json","stdio"]}}}
```

Other local clients can launch the same process or invoke the CLI directly.
The experimental adapter uses [newline-delimited stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)
and the [tools subset](https://modelcontextprotocol.io/specification/2026-07-28/server/tools).
It handles [2026-07-28 discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover)
with per-request version and client capabilities, plus the
[initialize handshake](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
for 2025-11-25 and 2025-06-18. Tool results carry the CLI envelope as structured
content and JSON text. Calls run serially. There is no streaming, cancellation of
a running write, HTTP transport, resource browsing or tool-driven model invocation.
Check discovery, a fictional search and refusal of another product with each
client version before sharing private data. The examples alone establish no
end-to-end provider compatibility.

## ODGI product review · pending

**Design Memory.** How can a designer resume an agent's reasoning without
granting authority to revise the practice? P01 and P05 favor a direct question,
P02 reserves decisions for people, P03 calls for revision references and P04
supports reversible trials. Alternatives included giving agents a project shell
or asking people to copy each record manually. The proposal pairs read-only
snapshots with optional separate drafts. It adds setup work and can surface
outdated context. No workspace layout depends on this choice.

**Design Evaluation.** Run `python3 -B test_agents.py -v` with fictional data.
Tests compare CLI and stdio retrieval, deny another project, check notification
handling, require a memory link for learning and reopen a pending rationale
without changing the index. Interaction evidence is limited to scripted exchanges.
A designer still needs to evaluate whether a pending draft is clear enough to
review and which clients may see each product.

**Design Learning candidate.** A pinned draft may help a designer resume a
review after switching clients when the same snapshot is available. A deleted
source or stale index could undermine that benefit. Next compare recovery
after a revision change and ask the reviewer to identify the unresolved choice
and contrary evidence. No principle, client or workflow has been approved here.

## Local interoperability check

Using an isolated fictional profile on macOS, Codex CLI 0.180.0 app-server
discovered eleven read tools, retrieved a matching record through
`mcpServer/tool/call` and returned a tool error for an unauthorized product.
The first discovery attempt exposed missing cache metadata. Discovery and
tool listing now specify private scope and zero lifetime. Claude Code 2.1.325
reported a connected stdio server using its MCP health check. That check
does not exercise a Claude tool invocation. Neither test used a hosted
model or established isolation of an agent running as the same user.

Literal text queries accept at most 1,024 characters and 64 terms in both
interfaces. Search source languages separately. Empty arguments select the
current snapshot within the authorized profile.
