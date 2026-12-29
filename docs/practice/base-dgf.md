# Base DGF v0.1 · local practice

The Base DGF helps experienced designers, design leads and their agents govern work across products. Start from a prior decision or from the design problem. The method in `odgi dgf schema` comes with the installation. Your eight collections start empty. Name a new framework with `odgi dgf init global "Studio"` or `odgi dgf init product "Book"` inside an existing ODGI project. The default on first write is product. Use a separate project root for each scope. Rename with the same scope and --rename.

## Build your own Design Governance Framework

- **Base DGF** supplies the method, record formats and tools. You supply every criterion. The public distribution contains no private studio practice.
- **Global DGF** holds reusable criteria in a dedicated project. A design lead can review one criterion and share a particular revision with a named product.
- **Product DGF** records local decisions, exceptions and outcomes. Review shared criteria individually. A product can reference, adopt or record a mandate for a specific revision.

For example, create a folder for a library catalog, run `odgi create catalog` inside it, then run `odgi dgf init product "Library experience"`. Later use `odgi dgf init product "Catalog experience" --rename`. This changes the display name. The project identifier for transfer remains `catalog`.

## Model an interaction before building it

Begin with the person, their task and what must remain visible. Compare at least two plausible arrangements when a choice matters. Inspect the existing library. Reuse a matching behavior, adapt a variant or prototype the missing pattern. Record why a new component is necessary and test it in the actual composition. Shared primitives can inherit common rules through links.

| Collection | Design question |
| --- | --- |
| Design Principles (`principles`) | What outcome do we protect and what trade-off do we accept? |
| Interaction Guidelines (`guidelines`) | How should the task work and where does the guidance stop? |
| Experience Patterns (`patterns`) | Which arrangement supports the situation and which alternatives were considered? |
| Design System (`system`) | What reusable element, token or variant implements it and where should it appear? |
| Component Contracts (`contracts`) | When should the component be used or avoided? Which states and access needs matter? |
| Design Evaluation (`evaluation`) | What was expected and what was observed on the reviewed revision? |
| Design Memory (`memory`) | What did we decide, why and with what outcome? |
| Design Learning (`learning`) | In what circumstances might the result apply again? What could disprove it? |

## A small example for humans and agents

Use the existing local CLI. Read the schema before writing. Each `put` consumes one UTF-8 JSON object on stdin. These examples use disposable records.

```sh
odgi --json dgf schema
echo '{"id":"compare","layer":"patterns","fields":{"situation":"Review a changed source","alternatives":"Stack or compare side by side","composition":"Keep both versions visible at reading size"}}' | odgi dgf put
echo '{"id":"trial","layer":"memory","links":["compare"],"fields":{"question":"Can a reviewer spot the change?","alternatives":"Stack or compare","rationale":"Preserve context","outcome":"Narrow screen lost selection"}}' | odgi dgf put
echo '{"id":"followup","layer":"learning","links":["trial"],"fields":{"lesson":"Preserve selection across versions","applies":"Narrow comparison","limits":"One observation","counterevidence":"Desktop kept selection","next_test":"Repeat with keyboard"}}' | odgi dgf put
odgi dgf list --search selection
odgi dgf history trial
odgi dgf check
```

Use fields from the schema, with a nonempty string for each. Optional files are project-relative evidence paths. An optional decision is an existing project decision ID. Links and conflicts name existing local records. Put a revision under the same id and layer with previous set to the exact last revision. Inspect history before changing an entry. Learning requires a memory link. Record unknown outcomes explicitly. Preserve dissent and check the business effect alongside the user outcome. Revisit after changes, objections and observed results. A lesson remains a candidate until reviewed through the decision workflow.

Check reports declared differences, changed evidence and dependent records. It does not infer semantic agreement, issue approvals or block Core operations. Inspect review in JSON even on exit zero. Revisit affected decisions using the existing challenge and review commands. Keep mandates in effect until an authorized amendment or a permitted, scoped exception with reason and expiry. Record the disposition and link the decision before revising a conflict.

## Agent workflow

Give a terminal agent the installed executable and the intended project directory. Ask it to run `odgi --json dgf schema`, `odgi --json dgf list` and `odgi --json dgf check`. Have it report open flags, propose a change and wait for your review. Send the complete reviewed object to `odgi --json dgf put` on stdin. On a stale revision, read `odgi --json dgf history ID` and reconcile the edits with the owner. Never retry by blindly replacing `previous`. Reserve confirmation, disclosure and adoption for authorized people.

Design Memory preserves cases across sessions. Search for an earlier outcome and inspect its pinned references before applying it elsewhere. Design Learning captures a human-authored hypothesis linked to at least one memory case. Record the next observation in a new revision. Neither operation changes a Core decision.

This experimental CLI tracks file contents, decision state, pinned revisions and explicitly declared conflicts. It cannot discover all semantic contradictions. There is no autonomous learning or automatic synchronization. A mandate records the reviewed mode. People enforce its scope and exceptions.

## Sharing a criterion

For selective transfer, save the exact fields object as sorted compact ASCII JSON (Python json.dumps with sort_keys=True and separators=(',', ':')). Attach that file to a project decision through evidence add. Review and commit the decision. In the global framework put the same fields with the file in files and the decision ID in decision. Check the text for clearance. Only the first five collections can be shared this way.

Run `odgi dgf share ID TARGET_PROJECT --confirm` after checking the destination. Output includes criterion fields, choice, source and target names, ID and revision. Transfer it privately. Confirm origin, authority, scope and applicable version outside the tool. The packet is unsigned. Project names are labels. In the target use `odgi dgf adopt reference --confirm` with the reviewed JSON on stdin. Use adopted for voluntary adoption or mandate for binding criteria. Updates require --previous with the target record revision. Existing links stay pinned and prompt review. Sync is manual. The CLI cannot authenticate human intent or prevent a local agent with account access from writing.

## Custody

Back up the entire private .odgi-local directory including the sibling .dgf file and the matching project. Data is local to the operating system account in plain text. Full cases remain outside Core 0.4 exchange. Preserve source files separately. There is no cloud call, implicit cross-project retrieval or model training. Existing projects can read empty collections without migration.
