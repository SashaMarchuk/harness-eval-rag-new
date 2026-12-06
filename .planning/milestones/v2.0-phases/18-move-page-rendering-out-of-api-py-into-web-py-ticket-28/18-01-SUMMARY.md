---
phase: 18-move-page-rendering-out-of-api-py-into-web-py-ticket-28
plan: 01
subsystem: web
tags: [refactor, fastapi, module-layout, prc-001]
requires:
  - phase: 17
    provides: shared _load_meeting lookup and the meeting page
provides:
  - HTML page routes and search page rendering in src/mnv/web.py
  - layout test tests/test_page_layout.py
  - PRC-001 screenshots of both pages
affects: [src/mnv/api.py, src/mnv/web.py]
tech-stack:
  added: []
  patterns:
    - "register functions in web.py add routes to the app built by mnv.api.create_app"
    - "function-level import in create_app breaks the api/web import cycle"
key-files:
  created:
    - tests/test_page_layout.py
    - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-search-results.png
    - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-meeting-page.png
  modified:
    - src/mnv/web.py
    - src/mnv/api.py
key-decisions:
  - "register_search_page and register_meeting_page (no APIRouter) keep app.routes flat"
  - "Page routes registered at their base positions, so /openapi.json stays byte-identical (OD-2)"
  - "mnv.web imports the lookups from mnv.api at top level; create_app imports mnv.web inside the function"
requirements-completed: [WEB-001, WEB-002, WEB-003, PRC-001]
duration: 3 min
completed: 2026-12-06
status: complete
commits: 3
plan_head_before: b6b0af5a4f7709820677555d39769df78e4e2a34
plan_head_after: 5bca875bcee84798e1c82f680948a82330ae26c3
actuals:
  tokens: 4600
  tasks: 3
  commits: 3
---

# Phase 18 Plan 01: Move page rendering into web.py Summary

**The search page route, the meeting page route and the search page renderers now live in `src/mnv/web.py`, served by the one app from `create_app`, with 44 responses byte-identical to base 2b024a6.**

## Accomplishments

- GET `/` and GET `/meetings/{meeting_id}` are defined in `src/mnv/web.py` (`register_search_page`, `register_meeting_page`). The JSON routes stay in `src/mnv/api.py`.
- `src/mnv/api.py` has no HTML: the AC1 grep prints 0 (it printed 22 at planning time) and it has no top-level import of `mnv.web`.
- A new layout test (6 cases) asks the real app which file defines each route and feeds it to the real PRC-001 `ui_paths`.
- The PRC-001 check now classifies this branch as a UI change through `src/mnv/web.py`. Two screenshots are committed.

Requirement text stays in `openspec/changes/add-web-ui/specs/` (WEB-001..003, API-001/002, PRC-001); behaviour is unchanged.

## Task commits

| Task | Name | Commit | Files |
| ---- | ---- | ------ | ----- |
| 1 (RED) | layout test, red on base | 311ea76 | tests/test_page_layout.py |
| 1 (GREEN) | move page routes and renderers | 5d308df | src/mnv/web.py, src/mnv/api.py |
| 2 | prove no behaviour change | no commit (every gate passed first run, no repo file changed) | - |
| 3 | screenshots | 5bca875 | ui-check/18-search-results.png, ui-check/18-meeting-page.png |

## Task 1: RED and GREEN

RED, on the unmodified source (`uv run pytest tests/test_page_layout.py -q`):

```
FAILED tests/test_page_layout.py::test_page_route_is_defined_in_a_ui_path[/]
FAILED tests/test_page_layout.py::test_page_route_is_defined_in_a_ui_path[/meetings/{meeting_id}]
2 failed, 4 passed
```

(`AssertionError: assert [] == ['src/mnv/api.py']`: the page routes were defined in a file that is not a UI path.)

GREEN, after the move: `6 passed`. Also: the four existing page and API test files `130 passed`; route-order command printed `route-order-ok` (`/api/search` mnv.api, `/` mnv.web, `/api/meetings/{meeting_id}` mnv.api, `/meetings/{meeting_id}` mnv.web); `uv run ruff check .` printed `All checks passed!`.

Acceptance greps (all as expected): AC1 grep on api.py = 0; `register_search_page` def = 1; `register_meeting_page` def = 1; function-level import line in api.py = 1; `from mnv.api import (` in web.py = 1; `NO_MATCHES` line in web.py = 1; new api.py docstring line = 1; new web.py docstring line = 1; `only builds strings` in web.py = 0.

## Task 2: no behaviour change

Snapshot script and base copy live outside the repo (`$TMPDIR/mnv-p18-tools/snapshot.py`, base built with `git archive 2b024a6 src`, import path checked). The URL list has 22 URLs, including `/openapi.json`, `/docs` and `/redoc`, each against an app with an index and an app without it.

```
captured 44 responses   (base)
captured 44 responses   (worktree)
BYTE-IDENTICAL-44
```

- Existing tests unchanged: `tests-ok` (`git diff --diff-filter=MDRTUXB 2b024a6 -- tests/` empty; only added test file is `tests/test_page_layout.py`).
- Protected files: `protected-ok` (`.github/`, `pyproject.toml`, `uv.lock`, `openspec/`, `data/` and the other `src/mnv` modules unchanged; `src/` changes are exactly `api.py` and `web.py`).
- Full suite: `uv run pytest -q` gave `401 passed` (395 existing + 6 new). `uv run ruff check .`: all checks passed. `ruff format --check` on the three touched files: `3 files already formatted`.

## Task 3: screenshots and PRC-001

Pages were built from real app output (`TestClient(create_app(index))` over `data/`) by a scratch script outside the repo, saved as `search.html` and `meeting.html` in `$TMPDIR/mnv-p18-pages`, then captured with:

```
playwright screenshot --channel chrome --viewport-size "900,700" --wait-for-timeout 500 "file://<tmp>/mnv-p18-pages/search.html"  <ui-check>/18-search-results.png
playwright screenshot --channel chrome --viewport-size "900,700" --wait-for-timeout 500 "file://<tmp>/mnv-p18-pages/meeting.html" <ui-check>/18-meeting-page.png
```

Repo-relative paths (for the ship step to link in the PR "Screenshots / video" section):

- `.planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-search-results.png` (44884 bytes): heading "Search meetings", query `billing` in the box, two results titled "Weekly sync — 2026-11-03" as links (Anna, 00:00:05 and 00:03:01) with snippets.
- `.planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-meeting-page.png` (68045 bytes): title "Product review — 2026-11-10" and nine utterances with time, speaker and text.

No visual change: Task 2 proved the pages byte-identical to base, so these are the same pages as before the move.

PRC-001: `prc-001-ui-pr-ok` (`ui_paths` of the branch diff is exactly `['src/mnv/web.py']`; `check()` with no body reports problems; `check()` with a markdown image link to the committed search PNG returns `[]`). `no-ci-or-dependency-change` printed. Zero `.html`, `.css` or `.js` files in the branch diff.

## Deviations from Plan

None - plan executed exactly as written.

Two small notes: Task 2 made no commit because no gate failed (the plan allows this). `STATE.md` and `state.json` already carried uncommitted orchestrator edits at start; they are included in the final metadata commit with the state updates.

## Flagged assumptions

- A1: a reviewer accepts one commented function-level import in `create_app` as the cycle breaker. The fallback (third module) is not built. Still open for review.
- A2: the expected count of 401 was met as one run on the final tree: `401 passed`.
- A3: `${TMPDIR}` stayed writable and stable across shell calls; the scratch scripts and captures were outside the repo and are not committed.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access; the moved code is verbatim, so the escaping (T-18-01) and fixed error messages (T-18-02) are unchanged. The byte-identical capture includes a script-tag query and the app without an index.

## Self-Check: PASSED

- Files exist: tests/test_page_layout.py, src/mnv/web.py, src/mnv/api.py, both PNGs.
- Commits 311ea76, 5d308df and 5bca875 are ancestors of HEAD.
