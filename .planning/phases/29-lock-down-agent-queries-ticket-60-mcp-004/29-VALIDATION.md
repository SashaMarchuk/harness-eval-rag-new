---
phase: 29
slug: lock-down-agent-queries-ticket-60-mcp-004
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-09
---

# Phase 29 validation strategy

Use pytest with the project's offline hash embedder, a temporary ingested store and the in-process MCP client. Use the actual first content item's text for size and error assertions. Run each focused test group as its task is implemented.

| MCP-004 scenario | Evidence to capture |
|---|---|
| Writes and other statements are rejected | SDK error flag and marker for each parser case, byte-for-byte store integrity via SHA-256, successful parser-classified read as control |
| A query that fails while running | DuckDB diagnostic survives translation into the client error |
| Files cannot be read | Failed reads and listings, with distinctive temporary fixture contents and filenames absent from the response |
| Row cap | Fetch bound and ordered result at, below, and beyond the boundary, including count and truncation flag |
| Output cap | Actual serialized character count, complete trailing rows omitted, count and flag consistent |
| Time limit | Monotonic elapsed time around the specified query, correct error class and a successful subsequent call |
| embed is bounded | Column rejection, exact and over-limit lengths and distinct counts, measured per-query memoization |

The canonical cases are in openspec/changes/add-mcp-retrieval/specs/mcp/spec.md. Run the dedicated module with `uv run pytest -q tests/test_mcp_query_safety.py` during execution. Run `uv run pytest` and `uv run ruff check .` at phase completion. The [phase verification report](29-VERIFICATION.md) records the completed checks and their results.
