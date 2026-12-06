---
phase: 14-search-page-ticket-22-web-001
plan: 01
subsystem: web
tags: [fastapi, html, search-page, escaping]
requires:
  - phase: 13-search-api-ticket-20-api-001
    provides: create_app, result_fields, _index_titles, INDEX_UNAVAILABLE, DEFAULT_K
provides:
  - "GET / search page in the existing FastAPI app (WEB-001)"
  - "shared _search_results helper and _INDEX_ERRORS tuple used by /api/search and /"
affects: [WEB-002 meeting view, WEB-003 result links]
actuals:
  tokens: 4200
  tasks: 3
  commits: 3
plan_head_before: d21a883c50cc8fc66ef871c8f3ae06d1b09804a0
plan_head_after: d1d6b2733dfe4f58d8d64470bd74205defca017f
tech-stack:
  added: []
  patterns:
    - "server-rendered GET form, stdlib html.escape on every dynamic value, zero JavaScript"
    - "one shared search helper and one shared exception tuple for API and page"
key-files:
  created: [tests/test_web.py]
  modified: [src/mnv/api.py]
key-decisions:
  - "Server-rendered page with stdlib html.escape; no template engine, no JavaScript (D-08, D-09)"
  - "Blank q returns the plain page before any index read (D-12)"
  - "503 page also shows the form with the typed q plus the fixed INDEX_UNAVAILABLE text (plan assumption A1)"
  - "A query with no search terms such as !!! shows No matches found. (plan assumption A2)"
requirements-completed: [WEB-001]
status: complete
---

# Phase 14 Plan 01: Search page at `/` Summary

The FastAPI app now serves a search page at `/`. It shows a search box, lists up to 5 results with title, speaker, time and snippet, shows `No matches found.` when nothing matches, and gives a 503 page with the fixed "build it with: mnv index" text when the index is missing or damaged.

## Tasks

| Task | Name | Commit |
| ---- | ---- | ------ |
| 1 | Tracer: form at `/` submits `status page` and lists the incident retro | bb3cec4 |
| 2 | Result fields, `No matches found.`, five results, escaping, echo, no links | f3fb140 |
| 3 | Blank query plain page; missing or damaged index gives 503 page | d1d6b27 |

## Red runs (TDD)

- Task 1, before the page existed: `3 failed` (GET / was 404).
- Task 2, before the message: `2 failed, 9 passed` (the two no-match cases failed).
- Task 3, before the 503 branch: `6 failed, 15 passed` (the six damaged-index cases failed).

## Final state

- `tests/test_web.py`: 21 tests. Full suite: 260 passed (239 at b8bc22a plus 21 new).
- `uv run ruff check .`: All checks passed!
- `tests/test_api.py` and `tests/test_api_meeting.py` unchanged: 76 passed (58 + 18). `tests/test_cli_search.py`, `tests/test_search.py`, `tests/test_api.py`, `tests/test_api_meeting.py` together: 111 passed.
- `git diff --quiet b8bc22a -- pyproject.toml uv.lock tests/test_api.py tests/test_api_meeting.py src/mnv/cli.py src/mnv/search.py src/mnv/index.py openspec/` exits 0. `pyproject.toml` and `uv.lock` are unchanged. Nothing was installed.
- No `index/` folder was created at the repository root.
- Tracer gate (Task 1): the `<verify>` commands were re-run end to end after the commit and passed (61, then 242 passed), so expansion went ahead.

## Deviations from Plan

None. The plan ran as written. `ruff format` reflowed one signature in `_render_page` onto a single line (100 characters); no behaviour change. `ruff format --check .` reports 13 files that were already unformatted before this plan (planning docs and older tests); out of scope, not touched.

## Known Stubs

None.

## Threat Flags

None. The new surface (`GET /`) is the one the plan's threat model covers (T-14-01 to T-14-06): every dynamic value is escaped, the 503 page never shows the exception, there is no script, link or external URL, and `FastAPI(...)` is unchanged (no `debug=`).

## Still to do (manual, not part of this plan)

The real-browser check and the PR screenshot (D-16, PRC-001) are still to be done in the UI-check step after execution. `uvicorn` is not installed and nothing here installs it.

## Self-Check: PASSED

- FOUND: src/mnv/api.py, tests/test_web.py
- FOUND commits: bb3cec4, f3fb140, d1d6b27 (all ancestors of HEAD)
