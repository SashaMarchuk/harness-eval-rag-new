---
phase: 17-meeting-page-meetings-id-ticket-23-web-002
plan: 01
subsystem: web
tags: [fastapi, html, server-rendered, escaping]
status: complete

requires:
  - phase: 12-meeting-api-get-api-meetings-id-ticket-21-api-002
    provides: GET /api/meetings/<id> lookup, title fallback, 404 and 503 behaviour
provides:
  - "GET /meetings/{meeting_id}: server-rendered page with title and every utterance (WEB-002)"
  - "_load_meeting: one API-002 lookup shared by the JSON route and the page"
  - "src/mnv/web.py: pure escaped HTML renderers for the page, the 404 page and the 503 page"
affects: [WEB-001 (t22 lane, same file src/mnv/api.py), WEB-003]

actuals:
  tokens: 5000
  tasks: 3
  commits: 3

plan_head_before: 9b8eb6517bbeb436bf81c108cc3141e31fe767fa
plan_head_after: dc9a81706864b15e23568fbff5573f05138307fd
commits: 3

tech-stack:
  added: []
  patterns:
    - "Page route catches the shared helper's HTTPException locally; /api/* keeps JSON errors"
    - "web.py imports only html.escape; messages are passed in, so no circular import"

key-files:
  created:
    - src/mnv/web.py
    - tests/test_web_meeting.py
  modified:
    - src/mnv/api.py

key-decisions:
  - "The API-002 lookup moved unchanged into _load_meeting; api_meeting and meeting_page both call it (D-01)"
  - "404 and 503 pages show fixed text only: never the id, exc.detail or exception text (D-05, D-07)"
  - "Each li carries data-seconds (the start second) as a hook for WEB-003; no script or external asset"

requirements-completed: [WEB-002]

duration: 20 min
completed: 2026-12-06
---

# Phase 17 Plan 01: Meeting page Summary

`/meetings/<id>` is a server-rendered page from the same lookup as `GET /api/meetings/<id>`: title in `<title>` and `<h1>`, one `li` per utterance (time, speaker, text) in transcript order, and HTML 404 and 503 pages, with every value escaped.

## Accomplishments

- Moved the API-002 lookup into `_load_meeting(index_dir, meeting_id)`. `api_meeting` is now one line and its JSON contract is unchanged (`tests/test_api_meeting.py` 18 passed, no diff).
- Added `src/mnv/web.py` with `render_meeting`, `render_not_found`, `render_unavailable`; inline CSS only, no link, script, image or other external asset.
- Added the `meeting_page` route. An unknown id gives a 404 HTML page (message `MEETING_NOT_FOUND`, the id is never echoed). A missing or damaged index gives a 503 HTML page (message `INDEX_UNAVAILABLE`, no path or OS error).
- Added `tests/test_web_meeting.py`: 22 cases covering the WEB-002 scenario, API parity for 3 meetings, 404 (3), 503 (5), escaping of title, speaker, text and file stem, title fallback (3), transcript order, same-second lines, title-only meeting, a 300-utterance meeting with a 610-character text, and no external resource.

## Task Commits

| Task | Commit | Description |
| ---- | ------ | ----------- |
| 1 (tracer) | 4e29ac0 | Shared lookup, renderer, page route, scenario and parity tests (4 tests) |
| 2 | a897fb7 | HTML 404 and 503 pages (8 tests) |
| 3 | dc9a817 | Escaping, fallback, order, adjacency, empty, long, nothing-external tests (10 tests) |

## TDD notes

- Task 2 red run: 8 failed (3 x 404, 5 x 503) against the Task 1 route, 4 passed; green after the change, 12 passed.
- Task 3 tests are characterization tests. All 10 cases passed on the first run, so no product code changed in Task 3.

## Verification

- `uv run pytest tests/test_web_meeting.py -q`: 22 passed
- `uv run pytest -q`: 261 passed, 0 failed
- `uv run ruff check .`: All checks passed!
- `uv sync --locked`: exit 0
- `git diff --quiet 5f99e64 -- pyproject.toml uv.lock tests/test_api_meeting.py tests/test_api.py src/mnv/search.py src/mnv/index.py src/mnv/ingest.py src/mnv/cli.py openspec/`: exit 0 (all unchanged)
- grep gates: `_load_meeting(index_dir, meeting_id)` appears 2 times; one `@app.get("/meetings/` route; `web.py` imports nothing from `mnv`

## Deviations from Plan

None - plan executed exactly as written. The file name `x<i>&y.txt` was accepted by the file system, so the fallback-title escaping test uses it as planned.

## Flagged assumptions

- A1: a lone surrogate in a hand-edited index.json could give a 500 instead of a 503, as in the reused API-002 lookup. Accepted (T-17-05); no code change.
- A2: an id with a slash never reaches the route and gets the framework's default JSON 404. Accepted; no path converter added.
- A3: the sibling lane t22 (WEB-001) also edits `src/mnv/api.py` (a `GET /` route, a `_search_results` helper, an `_INDEX_ERRORS` tuple). A merge conflict there is expected. Resolve it by keeping both routes and keeping the moved lookup's own except tuple `(SearchError, KeyError, TypeError)`.

## Still to do

- The PR screenshot (PRC-001) is not made here. The UI-check and ship steps make it. No server command or dependency was added; `pyproject.toml` and `uv.lock` are unchanged.

## Known Stubs

None.

## Threat Flags

None. The new route and pages are the surface the plan's threat model covers (T-17-01 to T-17-04 mitigated and tested).

## Self-Check: PASSED

- FOUND: src/mnv/web.py, tests/test_web_meeting.py, src/mnv/api.py
- FOUND commits: 4e29ac0, a897fb7, dc9a817
