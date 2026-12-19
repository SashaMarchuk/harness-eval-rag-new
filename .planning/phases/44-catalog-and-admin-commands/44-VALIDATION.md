---
phase: 44
slug: catalog-and-admin-commands
status: draft
---
# Phase 44 validation strategy

| OpenSpec check or owner decision | Plan and task | Evidence to collect |
| --- | --- | --- |
| ACC-006 The last admin, bootstrap CLI, D-01 | 44-01 task 1, 44-02 task 1 | Exit codes, concurrent transactions, persisted user state and first key |
| ACC-006 admin commands, D-02 | 44-01 tasks 1–2 | User, team, membership and grant operations and listings |
| ACC-001 A public collection and No grants | 44-01 task 3 | Exact sets |
| ACC-002 Through a team and effective access | 44-01 tasks 2–3 | Grant union, disabled and admin cases |
| ACC-004 Stored hashed, D-03 | 44-02 tasks 1–2 | CLI output, catalog rows and duplicate hints |
| ACC-005 An admin change | 44-01 tasks 1–2, 44-02 tasks 1–2 | Audit count, actor, command and target across all four command families |
| Offline pytest and Ruff | 44-02 task 2 | Full suite and lint exit codes |

Run each task’s automated check after implementation. Phase 45 owns the HTTP scenarios enumerated in OpenSpec task group 3.
