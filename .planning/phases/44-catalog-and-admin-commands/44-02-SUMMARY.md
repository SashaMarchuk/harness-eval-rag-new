---
phase: 44-catalog-and-admin-commands
plan: "02"
status: complete
subsystem: catalog
tags: [sqlite, cli, api-keys]
requires: [44-01]
provides: [key issuance, key listing, individual revocation]
affects: [phase-45]
tech-stack:
  added: []
  patterns: [digest storage, stable catalog identifiers]
key-files:
  created: [src/mnv/catalog_keys.py, tests/test_catalog_keys.py]
  modified: [src/mnv/catalog.py, src/mnv/admin_cli.py]
completed: 2026-12-20
commits: 2
plan_head_before: 08a3b8f3726eadd72b47c5084c6401ae7e8b1a4b
plan_head_after: 2b95be02766be0dfe892562ad613fa6c7464fddb
---

# Phase 44 Plan 02 — API keys

The key commands use the shared catalog transaction and audit dispatcher. Creation writes lifecycle metadata and a digest before returning the key. A stable integer identifier distinguishes entries with the same display hint.

| Task | Commit | Evidence |
| --- | --- | --- |
| Key operations | 08a7cc7 | The focused issuance test passed, including catalog contents, creation output, listing and audit. |
| Individual revocation | 2b95be0 | The CLI test created matching hints and checked that only the selected key acquired a revocation timestamp. |

`UV_OFFLINE=1 uv run pytest` passed 2,125 tests in 170.23 seconds with five deselected by the repository configuration. `UV_OFFLINE=1 uv run ruff check .` passed.

## Self-Check: PASSED

Both task commits and their implementation and test files are present.
