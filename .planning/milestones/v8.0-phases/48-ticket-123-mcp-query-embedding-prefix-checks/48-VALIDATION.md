---
phase: "48"
slug: ticket-123-mcp-query-embedding-prefix-checks
status: draft
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-20"
---

# Phase 48 validation

Use pytest with the existing synthetic store and offline provider fixtures. Record the selected case count and results during execution.

| Task evidence | Automated check |
|---|---|
| Six cases for STO-002 across the direct callback and guarded SQL. Record the baseline failures and the two positive controls. | `UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v` |
| Run the same cases after the fix. Inspect the mock request log for each case, the returned width on success and the field named on failure. | `UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v` |
| Check integration with existing MCP behavior and the rest of the project. | `UV_OFFLINE=1 uv run pytest` and `uv run ruff check .` |
