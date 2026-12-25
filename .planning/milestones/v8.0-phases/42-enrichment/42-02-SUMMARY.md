---
phase: 42-enrichment
plan: "02"
subsystem: cli, database
tags: [enrichment, extraction, duckdb, hash-embedder]
requires:
  - phase: 42-01
    provides: staged per-meeting note publication
provides:
  - transcript-validated item rows with configured embeddings
  - normalized dates, stable keys and exact-meeting cleanup
affects: [42-03, 42-04]
actuals:
  tokens: 6031
  tasks: 2
  commits: 2
commits: 2
plan_head_before: 7ab7b8cf77677752278ba84c0d31e501c15dd404
plan_head_after: df617b7e8e38d0a61927dc1104226097b9c37e65
tech-stack:
  added: []
  patterns: [local item validation, parameterized item insertion, meeting-wide replacement]
key-files:
  created: [src/mnv/enrich_items.py, tests/test_enrich_items.py, tests/fixtures/enrich/due-dates.json]
  modified: [src/mnv/enrich.py, src/mnv/enrich_store.py, src/mnv/store.py, tests/fixtures/enrich/replies.json, tests/test_enrich_publication.py]
key-decisions:
  - Validate the segment envelope through the existing role contract and validate each extracted entry locally.
  - Use the SHA-256 of the serialized identity inputs and replace all item rows for a meeting in the staged publication.
requirements-completed: [ENR-002, ENR-003, ENR-004]
duration: 4min
completed: 2026-12-20
status: complete
---

# Phase 42 Plan 02 Summary

Offline extracted-item validation and atomic publication with typed JSON fields, configured vectors, normalized dates and replay-safe keys.

## Task Commits

1. `b8bb70e` — Validate and persist extracted segment items.
2. `df617b7` — Normalize item dates and clean replaced meetings.

## Verification

All checks ran with `UV_OFFLINE=1`.

| Check | Result |
| --- | --- |
| `uv run pytest -q tests/test_enrich_items.py` (task 2.1) | 2 passed |
| `uv run pytest -q tests/test_enrich_items.py tests/test_build_lifecycle.py` | 31 passed |
| `uv run pytest -q tests/test_enrich_items.py tests/test_build_lifecycle.py tests/test_enrich_cli.py tests/test_enrich_publication.py` | 44 passed |
| `uv run ruff check .` | Passed |

The mixed reply and dated replay use `tests/fixtures/enrich/meeting.txt`. Tests inspect item rows through fresh DuckDB readers and exercise malformed envelopes, local rejection diagnostics, normalized Unicode comparisons, stable identity, replacement and deletion, and item-embedding failure during staged publication.

## Deviations from Plan

- [Rule 2] Updated the existing recorded and inline note-only replies in `tests/fixtures/enrich/replies.json` and `tests/test_enrich_publication.py` to include the new segment item's array contract. Existing validation and publication assertions remain intact. Included in `b8bb70e`.
- [Rule 1] Added a regression test for an embedding failure specifically during item insertion, after notes and windows have been written to the private store, and for person names occurring in meeting text. Included in `df617b7`.

## Self-Check: PASSED

The created files exist and both task commits are ancestors of the current branch head.
