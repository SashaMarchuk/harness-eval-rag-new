---
phase: 99-page-api-and-old-commands-on-the-one-store
plan: "01"
subsystem: cli
tags: [duckdb, search, doctor]
requires: []
provides: [shared ingest, shared search]
affects: [web, api]
tech-stack:
  added: []
  patterns: [read-only store counts, shared find ranking]
key-files:
  created: []
  modified: [src/mnv/cli.py, src/mnv/doctor.py, src/mnv/find.py, tests/test_cli_index.py, tests/test_cli_search.py, tests/test_cli_find.py, tests/test_cli_config.py]
key-decisions:
  - "Used the cached production model for the outage example and hash for ranking parity."
requirements-completed: [IDX-001, SRCH-001]
status: complete
completed: 2026-12-29
actuals:
  tokens: 9944
  tasks: 2
  commits: 2
  plan_head_before: f270cefef180ceee5b86e752aad9202428c98a78
  plan_head_after: 3d2db676fccc2c70caed1e8129be457e9f51165c
---

# Phase 99 Plan 01 Summary

The CLI adapters share ingest and find with read-only counts and a metadata-only doctor notice.

## Verification

- `nice -n 10 uv run pytest tests/test_cli_index.py tests/test_cli_doctor.py tests/test_doctor.py` passed 91 tests.
- `nice -n 10 uv run pytest tests/test_cli_search.py tests/test_cli_find.py tests/test_cli_config.py` passed 184 tests.
- `nice -n 10 uv run pytest tests/test_cli_search.py -m model` passed the separate cached-model test.

- IDX-001 and ONB-002 passed in `test_index_sample_data`, `test_index_then_offline_doctor`, `test_legacy_file_untouched` and `test_index_counts_whole_store`.
- SRCH-001 passed in `test_search_outage_cites_incident_retro_first` (cached model) and `test_search_matches_find_status` (hash).
- SRCH-002 covered 1 through 20 results from 25 meetings and rejected 0 and 21.

## Commits

- a763c22 — Shared ingest and doctor notice.
- 3d2db676fccc2c70caed1e8129be457e9f51165c — Shared search and CLI citations.

## Deviations

The shared query helper lives in `find.py` to serve both the page and the CLI. The hash embedder ranks product review first on the outage query. The cached default model ranks incident retro first. Both use the same ranking as find.

## Self-Check: PASSED
