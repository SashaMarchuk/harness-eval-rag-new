---
phase: 29-lock-down-agent-queries-ticket-60-mcp-004
plan: "02"
subsystem: api
tags: [mcp, duckdb, query-safety, embeddings]
requires:
  - phase: "27"
    provides: Official MCP SDK and local server factory
  - phase: "29-01"
    provides: Guarded DuckDB query executor
provides:
  - One guarded run_query registration on the existing server factory
  - Offline MCP client evidence for query safety and retrieval compatibility
affects: [MCP-002, MCP-003]
tech-stack:
  added: []
  patterns: [SDK ToolError translation, request-local store embedder, verbatim MCP text response]
key-files:
  created: [tests/test_mcp_query_safety.py]
  modified: [src/mnv/mcp_server.py, src/mnv/mcp_query_safety.py, src/mnv/semantic.py, tests/test_console_script.py]
key-decisions:
  - Resolve the store's embedder alias on the guarded query connection and load the backend on its first invocation.
  - Keep a single run_query registration in the server factory for ticket 59 to reuse.
requirements-completed: [MCP-004]
coverage:
  - id: D1
    description: Registered query admission, read-only annotation, and caller-visible diagnostics
    requirement: MCP-004
    verification:
      - kind: integration
        ref: tests/test_mcp_query_safety.py::test_registered_query_read
        status: pass
      - kind: integration
        ref: tests/test_mcp_query_safety.py::test_rejected_statement_preserves_sha256
        status: pass
      - kind: integration
        ref: tests/test_mcp_query_safety.py::test_query_error_keeps_duckdb_diagnostic
        status: pass
      - kind: integration
        ref: tests/test_mcp_query_safety.py::test_external_read_and_listing_denied
        status: pass
    human_judgment: false
  - id: D2
    description: Caller-visible result, deadline, and embedding limits
    requirement: MCP-004
    verification:
      - kind: integration
        ref: tests/test_mcp_query_safety.py
        status: pass
    human_judgment: false
actuals:
  tokens: 5353
  tasks: 2
  commits: 4
commits: 4
plan_head_before: 7424c6166ef23d5b1f64b6c6281e4b4765381910
plan_head_after: e95d460d3df6372b0c571fd6f86fdefac60c4836
duration: 6min 44s
completed: 2026-12-09
status: complete
---

# Phase 29 Plan 02: Guarded MCP Query Tool Summary

The MCP server exposes one read-only `run_query` tool that sends guarded DuckDB results as one JSON text item and preserves distinct rejection, execution, and timeout errors.

## Integration

- `src/mnv/mcp_server.py` owns the only `run_query` registration, SDK error translation, and result-cell formatting. The formatter abbreviates float vectors before the guard measures the JSON.
- `src/mnv/mcp_query_safety.py` owns the connection and response bounds. It resolves the store backend on that connection and initializes the model on the first admitted `embed` invocation. The CLI semantic search and the guarded query share the alias lookup in `src/mnv/semantic.py`.
- Ticket 59 can use the registered route and its existing callbacks for MCP-003.

## Verification

| Public SDK test | Result |
| --- | --- |
| `test_registered_query_read` | A read-only annotated tool returned ordered rows and the expected JSON envelope. |
| `test_rejected_statement_preserves_sha256` | All 12 cases returned `rejected:`. Each call preserved the store SHA-256. |
| `test_query_error_keeps_duckdb_diagnostic` | The SDK error preserved DuckDB's unknown-column diagnosis. |
| `test_external_read_and_listing_denied` | Both operations returned errors, exposed neither disposable fixture marker, and preserved the store digest. |
| `test_client_row_cap` | All seven cases returned the expected ordered prefix and truncation flag. |
| `test_client_output_cap` | The exact character limit, first overflow, escaped Unicode, oversized row and header, and truncated vectors all matched the expected SDK output. |
| `test_client_query_timeout` | The real client received `timeout:` after 5.009 seconds and the same client completed a follow-up query. |
| `test_client_embed_rejects_columns` | Both column cases were rejected without calling the backend, and follow-up reads succeeded. |
| `test_client_embed_budget` | Eight distinct texts and 1,000 characters succeeded. Nine or 1,001 produced `rejected:`. |
| `test_client_embed_memoization` | Repeated text invoked the store backend once per request. |

The three MCP-003 compatibility node IDs passed.

- `tests/test_mcp_query_safety.py::test_client_query_compatibility[ranking]`
- `tests/test_mcp_query_safety.py::test_client_query_compatibility[filter-and-join]`
- `tests/test_mcp_query_safety.py::test_client_query_compatibility[vector-abbreviation]`

Both query suites passed 65 tests. The full offline suite passed 610 tests, with the two model tests outside default selection. Repository Ruff and `git diff --check` passed.

## Task Commits

| Task | Commit | Result |
| --- | --- | --- |
| 1 | `d8ffb89` | Public admission and diagnostics tests |
| 1 | `c0d723d` | Guarded SDK registration and shared backend lookup |
| 2 | `3cc35af` | Public boundary and MCP-003 compatibility tests |
| Verification | `e95d460` | Exact dependency assertion aligned with the adopted SDK |

## TDD Gate Compliance

- Task 1 produced `RED_EVIDENCE_OK` from a fresh pytest JUnit report. The real SDK returned `Unknown tool: run_query`, which failed the planned success assertion. The tracer passed all 16 targeted cases after registration and on its feedback rerun.
- Task 2 exercised behavior already delivered by the guard and Task 1 adapter. The new tests passed on their first behavioral run, so this task added verification coverage.

## Deviations from Plan

- **Rule 3 — Shared store metadata lookup.** The initial integration left the DuckDB cursor active after reading one metadata row. The shared store embedder lookup drains its one-row metadata result before the guarded read. The existing CLI semantic suite and the public tracer both passed with this change.
- **Rule 3 — Adopted dependency assertion.** Ticket 58's manifest added `mcp>=2.3,<3`, which the existing exact dependency assertion did not include. The exact dependency assertion includes the adopted MCP SDK constraint. The targeted console-script tests and full suite passed.

## Performance

- Started at 2026-12-09T15:20:21Z
- Completed at 2026-12-09T15:27:05Z
- Two tasks and five changed files

## Self-Check: PASSED

All five changed files exist and the four measured task and verification commits are ancestors of the plan head.
