---
phase: 30-search-and-open-context-ticket-61-mcp-005-mcp-006
plan: "01"
subsystem: retrieval
tags: [mcp, duckdb, semantic-search, pytest]
requires:
  - phase: "25"
    provides: "Shared semantic ranker over the layered store"
provides:
  - "The Python search callable for the MCP server factory"
  - "A shared hash-ingested retrieval fixture"
affects: ["27-02", "30-03"]
tech-stack:
  added: []
  patterns: ["Store-backed search projections", "Bound DuckDB meeting predicate"]
key-files:
  created: [src/mnv/mcp_search.py, tests/test_mcp_search_payload.py]
  modified: [src/mnv/semantic.py, tests/conftest.py]
key-decisions: []
requirements-completed: [MCP-005]
actuals:
  tokens: 2999
  tasks: 2
  commits: 4
commits: 4
plan_head_before: d4c25e8f8ae31f6520aa884fa03a8a0458278ddb
plan_head_after: 0dcfb1b7e1c7f636272622387bc7ba4bc83bfd07
duration: 4min
completed: 2026-12-09
status: complete
---

# Phase 30 Plan 01 — Semantic search payload

**The MCP search callable returns results from the same ranker as `mnv semantic` and filters candidate rows in DuckDB.**

- Started at 2026-12-09T15:25:10Z and completed implementation at 2026-12-09T15:29:24Z.
- Completed two tasks across four source and test files.

## Implementation

- `src/mnv/semantic.py` carries native relationship and speaker metadata alongside the CLI labels. The search still resolves the backend from the store, embeds the query once and sorts by full-precision score and ID.
- `src/mnv/mcp_search.py` exports `search_payload(store_dir: Path, query: str, layer: str = "all", limit: int = 5, meeting_id: str | None = None)`. It validates arguments and projects each ranked hit for the server factory.
- `tests/conftest.py` provides a real ingest through the hash backend. `tests/test_mcp_search_payload.py` checks installed-command parity and the OpenSpec cases against that store. [MCP-005](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-005-semantic-search-tool)

## Task commits and TDD

| Task | RED | GREEN |
| --- | --- | --- |
| 30-01.1 | `657e304`. The meeting metadata assertion retrieved the source row and found the prior hit lacked its meeting ID. | `317674a`. CLI parity, layer metadata and CLI regressions passed twice, including the tracer re-run. |
| 30-01.2 | `e3a8e66`. The tied unfiltered winner incorrectly survived a requested meeting filter. The zero-limit case also reached the intentionally missing store. | `0dcfb1b`. Both tests passed with the new predicate and validation. |

The GSD evidence checker accepted all three captured pytest JUnit reports as `RED_EVIDENCE_OK`.

## Verification

| Check | Result |
| --- | --- |
| Task 1 selectors and semantic CLI regressions | 22 passed on both runs |
| `uv run --locked --offline pytest -q tests/test_mcp_search_payload.py tests/test_cli_semantic.py` | 37 passed |
| `uv run --locked --offline ruff check .` | Passed |
| Standalone Python import and signature inspection | Passed |

Plan 30-03 provides SDK registration and the integrated repository test run.

## Deviations from plan

None.

## Self-Check: PASSED

All four files exist. All four task commits are ancestors of HEAD.
