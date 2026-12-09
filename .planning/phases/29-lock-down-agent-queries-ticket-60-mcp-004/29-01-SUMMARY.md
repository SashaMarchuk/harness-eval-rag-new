---
phase: 29-lock-down-agent-queries-ticket-60-mcp-004
plan: "01"
subsystem: database
tags: [duckdb, mcp, query-safety, embeddings]
requires:
  - phase: "24"
    provides: Ingested DuckDB layer store and hash embedder
provides:
  - Callable guarded query executor and shared limit constants
  - Offline real-store coverage for query admission, isolation, deadlines, and result limits
affects: [29-02, MCP-002, MCP-003]
tech-stack:
  added: []
  patterns: [DuckDB statement admission, bind-time checks, scoped interrupt timer, bounded fetch]
key-files:
  created: [src/mnv/mcp_query_safety.py, tests/test_mcp_query_safety_core.py]
  modified: []
key-decisions:
  - "Serialize guarded calls because DuckDB shares Python UDF registrations between connections to the same database."
  - "Disable DuckDB progress output before locking configuration to protect MCP stdio."
  - "Return the measured JSON string directly so the MCP adapter can send it verbatim."
requirements-completed: []
coverage:
  - id: D1
    description: Guarded read-only store execution with parser admission and external-access denial
    requirement: MCP-004
    verification:
      - kind: integration
        ref: tests/test_mcp_query_safety_core.py
        status: pass
    human_judgment: false
  - id: D2
    description: Request-local embedding budget and connection-owned interruption
    requirement: MCP-004
    verification:
      - kind: integration
        ref: tests/test_mcp_query_safety_core.py
        status: pass
    human_judgment: false
  - id: D3
    description: Bounded cursor consumption and measured JSON row prefix
    requirement: MCP-004
    verification:
      - kind: integration
        ref: tests/test_mcp_query_safety_core.py
        status: pass
    human_judgment: false
actuals:
  tokens: 4850
  tasks: 3
  commits: 6
commits: 6
plan_head_before: fca00534515ed3f8d86797235d7118d350b64a34
plan_head_after: 8ddb147dee088618dba3d2a98fd59871e6c8a7b3
duration: 7min
completed: 2026-12-09
status: complete
---

# Phase 29 Plan 01: Guarded DuckDB Query Executor Summary

A guarded DuckDB call parses agent SQL, runs approved reads on a locked read-only connection, and returns the largest ordered row prefix that fits the response budget.

## Performance

- Duration approximately 7 minutes
- Started at 2026-12-09T15:11:17Z
- Completed on 2026-12-09 at 15:18 UTC
- Three tasks and two implementation files

## Accomplishments

- Verified query admission, settings, diagnostics, and unchanged store-file SHA-256 across denied statements. Both file reads and directory listing attempts against disposable fixtures were denied.
- Verified constant binding, request-local hash embedding, and deadline cleanup. The synthetic long-running DuckDB query returned a timeout after about five seconds and a follow-up query succeeded.
- Verified one bounded cursor fetch and complete leading rows at the row and serialized-character boundaries, including Unicode, escapes, vector formatting, and column metadata.

## Verified integration contract

Import `execute_query` and `QueryError` from `mnv.mcp_query_safety`.

```python
execute_query(
    store_dir: Path,
    sql: str,
    *,
    embed_text: Callable[[str], Sequence[float]],
    format_cell: Callable[[object], object],
) -> str
```

- Pass the directory containing `STORE_FILE`. The query call owns its connection. Resolve store backend metadata and close the metadata connection before delegating.
- `embed_text` computes one vector with the store's backend and supplies its Python float sequence. `format_cell` receives each DuckDB cell in the candidate prefix and returns its JSON-ready representation.
- Success returns the measured JSON text containing `columns`, `rows`, `row_count`, and `truncated`. Send that string verbatim as MCP text.
- Expected failures expose `QueryError.marker` and `.message`. `str(exc)` is ready for the SDK's `ToolError` and begins with `rejected:`, `error:`, or `timeout:`.
- Import `MAX_ROWS` (100), `MAX_OUTPUT_CHARS` (20,000), `QUERY_TIMEOUT_SECONDS` (5), `MAX_EMBED_TEXTS` (8), and `MAX_EMBED_CHARS` (1,000) for schema descriptions.

Plan 29-02 owns the public SDK round-trip and the MCP-004 completion check.

## Task Commits

| Task | RED | GREEN |
| --- | --- | --- |
| Read a real store through one guarded connection | `9fbcc71` | `42ed24b` |
| Bind embedding arguments and interrupt over-budget work | `1613475` | `142e197` |
| Return the largest complete row prefix within both limits | `3faee43` | `8ddb147` |

## Verification

- `uv run --offline --no-sync pytest -q tests/test_mcp_query_safety_core.py` passed all 33 core tests.
- `uv run --offline --no-sync pytest -q` passed all 578 default tests. The two model tests were outside the default selection.
- `uv run --offline --no-sync ruff check .` passed repository lint.
- All commands used the existing environment in the assigned worktree.

## TDD Gate Compliance

Every RED run produced a fresh pytest JUnit report and received `RED_EVIDENCE_OK` before its GREEN commit.

| Task | RED assertion | Observed failure |
| --- | --- | --- |
| 1 | `test_guarded_store_read` checks both safety settings | The read returned external access enabled and configuration unlocked. |
| 2 | `test_deadline_lifetime[success]` checks timer startup and teardown | The successful read recorded only connection close. |
| 3 | `test_fetch_consumption_bound[1000]` checks the production cursor | The cursor consumed 1,000 rows via `fetchall`. |

## Deviations from Plan

- **Rule 1 — Concurrent callback isolation.** DuckDB shares Python UDF registrations for overlapping connections to the same database. Guarded calls now serialize their connection lifetime and include lock wait in the deadline. The concurrent-call regression test passed in `142e197`.
- **Rule 2 — Keep transport stdout clean.** The real timeout test exposed DuckDB progress output. The executor disables it before locking configuration, and the subprocess test confirms the timeout result and follow-up read arrive without progress output. Fixed in `142e197`.

## Self-Check: PASSED
