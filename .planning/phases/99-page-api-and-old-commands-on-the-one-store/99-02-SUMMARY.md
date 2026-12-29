---
phase: 99-page-api-and-old-commands-on-the-one-store
plan: "02"
subsystem: web
tags: [duckdb, api, search]
requires: [99-01]
provides: [shared web searches and meeting lookup]
affects: [api, web, serve]
tech-stack:
  added: []
  patterns: [shared ranking, read-only meeting lookup]
key-files:
  created: []
  modified: [src/mnv/api.py, src/mnv/cli.py, src/mnv/web.py, tests/test_api.py, tests/test_api_meeting.py, tests/test_cli_serve.py, tests/test_web.py, tests/test_web_meeting.py]
key-decisions:
  - Used an opt-in source for the Markdown test under SRC-012.
requirements-completed: [API-001]
status: complete
completed: 2026-12-29
duration: 10min
actuals:
  tokens: 16956
  tasks: 2
  commits: 2
  plan_head_before: 42467dd4382c11fafbb39a4da4af7df70c588cb8
  plan_head_after: 2f86552298c577497798549fc42bec862eaccadf
---

# Phase 99 Plan 02 Summary

The API and page use the configured find path and open meeting rows on demand. The serve command passes the selected directory even before a store exists.

## Verification

- `nice -n 10 uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_cli_serve.py` passed 115 tests offline.
- `nice -n 10 uv run pytest tests/test_web.py tests/test_web_meeting.py tests/test_question_web.py tests/test_null_display.py` passed 76 tests offline.
- API-001 passed in `test_scenario_charged_twice_finds_weekly_sync_first`, `test_status_page_matches_find_order_and_times`, `test_docx_and_markdown_searches_open_ordered_utterances` and `test_serve_validates_options_and_runs_uvicorn`.
- The 25-window fixture returned 5, 6 and 20 rows at the respective limits. The CLI returned 21 rows and the API rejected 21 with HTTP 400.
- API-002 and WEB-001 through WEB-003 passed, including `test_scenario_result_opens_weekly_sync_at_00_01_02`.

## Commits

- 46660be — API and serve integration.
- 2f86552 — Page and meeting integration.

## Deviations

The parent worker migrated the null display fixtures. The existing translation tests passed without modification. The no-hit tests use a valid empty store because vector ranking also returns results without keyword matches.

## Handoff

For PRC-001, the UI check should serve the sample store, search and open a result, then capture the changed page. Shipping should attach the screenshot to the pull request description and confirm it renders.

## Self-Check: PASSED
