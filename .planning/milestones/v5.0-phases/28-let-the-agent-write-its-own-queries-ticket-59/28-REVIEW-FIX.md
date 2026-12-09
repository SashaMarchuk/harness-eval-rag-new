---
phase: 28-let-the-agent-write-its-own-queries-ticket-59
fixed_at: 2026-12-09T16:00:59.927109+00:00
review_path: .planning/phases/28-let-the-agent-write-its-own-queries-ticket-59/28-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

## WR-01 — Fixed in `eb0a719`

Routed all four public MCP readers through `open_store_reader`. The new SDK regression test reproduced the DuckDB configuration mismatch before the fix and passed afterwards. The query and query safety suites passed all 87 tests, including all six MCP-002 and MCP-003 scenarios.

The first full-suite run exposed a direct caller that holds a default DuckDB connection while fetching children. Commit `c2eba54` retains the default connection mode for direct callers and selects the guarded mode at every MCP entry point. Both the existing child-order test and the new public-client test passed together.

Final gates passed. `uv run pytest` reported 681 passed and two opt-in model tests deselected. `uv run ruff check .` and `git diff --check` passed.
