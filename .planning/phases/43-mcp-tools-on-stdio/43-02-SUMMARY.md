---
phase: 43-mcp-tools-on-stdio
plan: "02"
status: complete
subsystem: search
tags: [mcp, hybrid-search, enrichment]
requires: [43-01]
provides: [register_search, enriched-ranking]
affects: [43-04]
tech-stack:
  added: []
  patterns: [per-type BM25, reciprocal rank fusion, scoped cursors]
key-files:
  created: []
  modified: [src/mnv/find.py, src/mnv/mcp_search.py, tests/test_find.py, tests/test_mcp_search_payload.py]
key-decisions:
  - Bind cursor offsets to the query, selected stores and filters.
  - Calculate missing item statistics from persisted text at query time.
requirements-completed: [MCP-005, MCP-008]
duration: 7min
completed: 2026-12-25
commits: 11
plan_head_before: f0ed0ffe5d7a04bc09f27130a2a579c8ae3e25b0
plan_head_after: 1e5d0d833e461cff91c3092bbf76d1ce18b61532
actuals:
  tokens: 5165
  tasks: 2
  commits: 11
---

# Phase 43 Plan 02 — Hybrid search

The SDK search handler uses the existing ranker and reads enriched items directly from the store. The tests verified that changing either keyword overlap or stored vectors can change the order.

## Verification

- `uv run pytest tests/test_mcp_search_payload.py` passed 35 checks at the first task gate.
- `uv run pytest tests/test_find.py tests/test_mcp_search_payload.py` passed 51 checks.
- `uv run pytest tests/test_mcp_retrieval.py` passed 30 checks.
- Ruff passed on the four changed files.

## Commits

The shared worktree range includes seven commits from other plans. This plan owns four commits.

- `1b20554` SDK search tests
- `0af07f7` Search registration and pagination
- `d6a3baf` Enriched ranking and citation tests
- `1e5d0d8` Enriched ranking and strict limit validation

## Deviations

The SDK masked errors raised inside the original limit validator. Strict integer validation and a range check inside the handler restored actionable messages. The integration tests verified this correction.

## Self-Check: PASSED
