---
phase: 99-page-api-and-old-commands-on-the-one-store
plan: "04"
subsystem: integration
tags: [duckdb, cli, api, web]
requires: [99-03]
provides: [single quick start, installed command coverage]
affects: [cli, api, web]
tech-stack:
  added: []
  patterns: [shared search adapter, read-only store checks]
key-files:
  created: []
  modified: [README.md, tests/test_cli_errors.py, tests/test_console_script.py, tests/test_reader_limits.py, tests/test_path_local.py, tests/test_path_checks.py, tests/test_cli_help.py, tests/test_cli_ingest.py, tests/test_null_display.py, tests/test_api.py, src/mnv/store.py, src/mnv/find.py, src/mnv/cli.py]
key-decisions:
  - "Applied D-06 and the output decision in ticket 230 comment 5."
requirements-completed: [IDX-001, SRCH-001, API-001]
status: complete
completed: 2026-12-30
---

# Phase 99 Plan 04 Summary

Updated the quick start and verified installed commands, diagnostics, paths and display behavior. The shared adapter preserves vector ranking for punctuation-only queries. The integration checks use a synthetic store and an invalid legacy file.

## Scenario checks

- IDX-001 passed in `test_index_sample_data`. The regression `test_index_then_offline_doctor` passed. The tests `test_legacy_file_untouched` and `test_hidden_operation` checked the existing file.
- SRCH-001 passed in `test_search_matches_find_status` and `test_search_outage_cites_incident_retro_first`. The latter ran with cached production weights. The hash fixture returned a different first hit for the outage query.
- API-001 passed in `test_scenario_charged_twice_finds_weekly_sync_first`, `test_serve_validates_options_and_runs_uvicorn`, `test_status_page_matches_find_order_and_times` and `test_docx_and_markdown_searches_open_ordered_utterances`.
- The synthetic large input check returned 720 utterances per format for TXT, VTT, SRT, JSON, DOCX and Markdown. The API returned 5, 6 and 20 rows. The boundary test measured the available 21st row with find. The legacy CLI returned 20 rows and rejected 21.

## Verification

- `nice -n 10 uv run pytest -m model tests/test_cli_search.py` passed the cached outage scenario.
- `nice -n 10 uv run pytest` passed 4,233 tests in 794.29 seconds with 6 model tests deselected.
- `nice -n 10 uv run pytest tests/test_no_local_paths.py tests/test_path_checks.py` passed 9 tests.
- `nice -n 10 uv run ruff check .` passed.
- `nice -n 10 openspec validate --all --strict` passed 26 checks.
- `git diff --check` passed.

## Commits

- 8efba20 — Installed command checks and quick start.
- 581cb5a and e989e97 — Search parity and vector ranking.

## Handoff

The UI check captures the sample page for PRC-001. Shipping attaches the image to the pull request.
