---
phase: 44-catalog-and-admin-commands
plan: "01"
status: complete
subsystem: catalog
tags: [sqlite, cli]
requires: []
provides: [catalog principals, grants, CLI audit, effective access]
affects: [44-02, phase-45]
tech-stack:
  added: []
  patterns: [SQLite WAL, serialized mutations]
key-files:
  created: [src/mnv/catalog.py, src/mnv/admin_cli.py, src/mnv/audit.py, tests/test_catalog_admin.py]
  modified: [src/mnv/cli.py]
completed: 2026-12-20
commits: 3
plan_head_before: a3ec0874d66701b3374eab1122d799c0ab3d2d99
plan_head_after: 9113d1cc3a4d0aad445865c0cf8dcb7678f6e985
---

# Phase 44 Plan 01 — Catalog principals and grants

The host CLI manages users, teams, memberships and grants through a shared SQLite transaction dispatcher. A single catalog query resolves a user's readable set against the configured collection universe.

| Task | Commit | Check |
| --- | --- | --- |
| Users, guard and CLI audit | 1e2c7db | Two user tests passed, including concurrent demotions |
| Teams, memberships and grants | d2db67b | Three catalog tests passed |
| Effective access | 9113d1c | Four catalog tests passed |

`UV_OFFLINE=1 uv run pytest -q tests/test_catalog_admin.py` passed. `uv run ruff check .` passed after fixing import order.

## Self-Check: PASSED

All three task commits and their source and test files are present.
