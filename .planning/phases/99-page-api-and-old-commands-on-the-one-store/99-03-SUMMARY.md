---
phase: 99-page-api-and-old-commands-on-the-one-store
plan: "03"
subsystem: demo
tags: [duckdb, search, demo]
requires: [99-02]
provides: [in-memory keyword fallback]
affects: [cli, api, web]
tech-stack:
  added: []
  patterns: [in-memory BM25, transactional store tests]
key-files:
  created: []
  modified: [src/mnv/index.py, src/mnv/demo.py, src/mnv/search.py, tests/test_index.py, tests/test_demo.py, tests/test_search.py]
key-decisions: []
requirements-completed: [IDX-001, SRCH-001, API-001]
status: complete
completed: 2026-12-29
actuals:
  tokens: 6154
  tasks: 1
  commits: 1
  plan_head_before: 2f86552298c577497798549fc42bec862eaccadf
  plan_head_after: 8c245dc6ac40e42e0a75eb8d9dfbd2331548523c
---

# Phase 99 Plan 03 Summary

The offline fallback now scores bundled transcripts in memory. Removed the obsolete JSON reader, writer and folder builder. The demo suggests ingest and find.

## Verification

- The new fallback test first failed because it found the old index directory during scoring.
- `nice -n 10 uv run pytest tests/test_demo.py tests/test_index.py tests/test_search.py` passed 49 tests in 2.47 seconds with `HF_HUB_OFFLINE=1`.
- The store tests exercised failed publication, competing imports and rollback. Search tests measured 5 and 6 hits and snippets at 160 and 161 characters.
- Scoped Ruff and `git diff --check` passed. Only the doctor notice refers to the old filename in production code.

## Commits

- 8c245dc6ac40e42e0a75eb8d9dfbd2331548523c — Remove the JSON backend and keep demo scoring in memory.

## Deviations

None.

## Self-Check: PASSED
