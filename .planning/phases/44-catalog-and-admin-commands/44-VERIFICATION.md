---
phase: 44-catalog-and-admin-commands
verified: 2026-12-19T19:14:00Z
status: passed
score: 5/5
behavior_unverified: 0
overrides_applied: 0
human_verification: []
covered_files: [".planning/phases/44-catalog-and-admin-commands/44-01-PLAN.md", ".planning/phases/44-catalog-and-admin-commands/44-01-SUMMARY.md", ".planning/phases/44-catalog-and-admin-commands/44-02-PLAN.md", ".planning/phases/44-catalog-and-admin-commands/44-02-SUMMARY.md", "src/mnv/admin_cli.py", "src/mnv/audit.py", "src/mnv/catalog.py", "src/mnv/catalog_keys.py", "src/mnv/cli.py", "tests/test_catalog_admin.py", "tests/test_catalog_keys.py"]
covered_digest: "v4:sha256:d3ea8566b16b8c383700387eba8e09f4a46fbbf16aaaf9171ffb09de4d3056fb"
---

# Phase 44 verification

Verified the five plan checks at implementation commit `5d04daa` against the [access delta](../../../openspec/changes/add-enrichment-and-access/specs/access/spec.md) and [task group 3](../../../openspec/changes/add-enrichment-and-access/tasks.md). This was the initial verification.

| Plan check | Verdict | Observed evidence |
| --- | --- | --- |
| 44-01 §1 · ACC-006 · D-01 | Verified | `test_users_commands_and_guard` observed exit 1 on all three protected operations and compared both users and audit records afterward. A second connection racing to demote another admin produced exit codes 0 and 1 and left one admin in `test_users_concurrent_admin_guard`. |
| 44-01 §2 · ACC-001, ACC-002 · D-02 | Verified | `test_readable_collections` compared exact sets from persisted CLI grants for a member, another reader, enabled and disabled admins, and an unknown principal. Removing membership, removing a direct grant, and disabling the user reduced the set on the same open catalog connection. |
| 44-01 §3 · ACC-005 | Verified | `test_teams_grants_and_audit` parsed the audit file after each successful grant or team mutation. The team grant on `eng` appended exactly one CLI event naming the command and collection. The key tests also compared issuance and revocation records to their stable IDs. |
| 44-02 §1 · ACC-004 | Verified | `test_key_issuance_storage_and_listing` compared captured output, each key-row column, its digest, metadata, and the exact listing. Production calls `secrets.token_urlsafe(32)`. The test substituted a deterministic token and checked the requested byte count. |
| 44-02 §2 · ACC-004 · D-03 | Verified | `test_revoke_by_id_with_matching_hints` issued two synthetic credentials with equal hints, compared distinct IDs, revoked the second, queried both rows, and verified that only the second acquired a revocation timestamp. |

## Admin commands and wiring

The six tests exercised the registered `mnv.cli.main` entry point with temporary YAML configuration and real SQLite files. User tests covered add, list, remove and all four set flags, including first-admin creation and WAL mode. Team tests observed membership and whole-team operations, foreign-key failures, member listings and cascading deletes. Grant tests checked user, team and public principals, duplicates, listing and removal. Key tests exercised create with and without expiry, list, and revoke.

`cli.py` registers the four parser families and calls `run_admin`. In `admin_cli.py`, handlers use `open_catalog`, `change_user`, `create_key`, and `revoke_key` directly. List handlers serialize rows from SQLite queries. Writes use `BEGIN IMMEDIATE` and emit audit events through `audit_change`. The four declared artifacts passed GSD artifact checks. The generic key-link matcher missed both Python module imports. Inspection of these calls and the CLI-to-database tests confirmed both links.

## Checks and scope

- Ran the six named tests in `tests/test_catalog_admin.py` and `tests/test_catalog_keys.py` with `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q`. All six passed in 0.41 s.
- The GSD decision parser could not read the bullet format in `44-CONTEXT.md`. The results above cover D-01 through D-03 individually.
- The source scan found no outstanding debt markers in the phase's implementation or tests. The plans declare no shell probes or human checks.
- The five HTTP scenarios listed in task group 3 are assigned to phase 45. Both phase 44 roadmap acceptance checks have executable evidence above.

The full offline check `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest` passed with 2,125 tests passing and 5 deselected in 164.01 seconds. Lint passed with `UV_OFFLINE=1 uv run ruff check .`.
