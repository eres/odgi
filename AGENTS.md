# Working on the ODGI workspace

For workspace design, interaction, UX evaluation or related implementation,
recover the current question from the source checkout. Use the explicitly
authorized Workspace profile and run:

```sh
python3 -B -m maintainers.design.workspace_memory status "$PROFILE"
printf '%s\n' '{}' | python3 -B -m maintainers.design.workspace_memory agents "$PROFILE" call resume
```

The command checks freshness and retrieves selected passages only when invoked.
There is no automatic session recovery or indexing. If the profile or index
is missing or the snapshot is stale, use the [maintainer setup and refresh
commands](maintainers/design/workspace-memory.md) when authorized. If retrieval
fails or reports missing context, read [Resume here](maintainers/design/continuity.md#resume-here),
the relevant section of the [adaptive draft](maintainers/design/adaptive-interaction.md)
and [workspace scope](docs/practice/workspace-design.md) directly. Report missing
evidence and check the implementation at the current revision. If working from
a distribution, consult the source repository for the maintainer notes.

Resume the recorded question. Distinguish human decisions, proposals and observed
behavior. Ask only for missing information that affects the work. Preserve
unresolved disagreements. When the direction changes, update continuity with
the rationale, evidence and remaining uncertainty. Keep private practice,
personal memory and customer material out of public history.

These instructions concern development of this workspace. Keep them and
`maintainers/design/` out of the distribution inventory and adopter data.
