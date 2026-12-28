---
phase: 72-error-contract
plan: "01"
requirements-completed: [ONB-003]
---

# Phase 72 plan 01

Implemented the three tasks in 53e2ece (CLI diagnostics, tests and README) and fee3236 (existing store rebuild guidance). The parser inventory covers 22 commands with 23 cases. The batch tests exercise real local manifests and stores. The listener tests capture the bind exception before Uvicorn exits.

Debug output uses original frames and exception types. It omits raw exception messages, source excerpts and locals. The CLI labels its handling point when the command receives only text. No diagnostic origin decision remains open.

The branch stayed on the assigned harness worktree. The milestone opening commit was the latest merged evidence. No other phase had merged a plan. The new command lanes will need to append cases alongside their registrations.

## Checks

- `uv run pytest -q tests/test_cli_errors.py` — 61 passed.
- Focused command and batch tests — 167 passed.
- Focused CLI, Drive, evaluation and configuration rerun — 313 passed.
- `uv run pytest` — 2758 passed, 5 deselected, 1 expected failure.
- `uv run ruff check .` — passed.
- `openspec validate --all --strict` — 25 passed.
- `git diff --check` — passed.
