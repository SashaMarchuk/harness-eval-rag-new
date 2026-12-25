# Phase 44 — Catalog and admin commands

<domain>

OpenSpec task group 3 defines the catalog and host CLI work. Group 4 (phase 45) owns the HTTP scenarios listed in tasks.md, including the server portion of first-admin bootstrap.

</domain>

<decisions>

SashaMarchuk resolved all three parts of ticket 116, comment 4, in the recorded answer in comment 5.

- **D-01 · Admin changes (ACC-002, ACC-006).** Count enabled admins. Check the count and apply the requested change in one catalog transaction. Removing, demoting or disabling the last enabled admin exits 1 and preserves the prior state. An empty catalog permits creation of its first admin.
- **D-02 · Team membership (ACC-001, ACC-002, ACC-006).** Use `mnv teams add TEAM --user USER` for an existing user and team. Use `mnv teams remove TEAM --user USER` to remove only that membership. Omitting `--user` targets the team itself. Show members in `mnv teams list`.
- **D-03 · Individual key revocation (ACC-004).** Assign a stable, non-secret catalog ID to each key. Display the ID beside the masked hint in `mnv keys list` and keep the digest out of the listing. Use `mnv keys revoke ID` to select exactly one key even when hints match. The operator needs only the ID.

</decisions>

<canonical_refs>

- `openspec/changes/add-enrichment-and-access/proposal.md`
- `openspec/changes/add-enrichment-and-access/design.md`
- `openspec/changes/add-enrichment-and-access/specs/access/spec.md` (ACC-001, ACC-002, ACC-004, ACC-005, ACC-006)
- `openspec/changes/add-enrichment-and-access/tasks.md` (groups 3 and 4)
- Ticket 116, comment 5, answer from SashaMarchuk (D-01 through D-03).

</canonical_refs>

<code_context>

The host command parser is in `src/mnv/cli.py`. Its `main` function already uses nested argparse subcommands for the config command family.

</code_context>
