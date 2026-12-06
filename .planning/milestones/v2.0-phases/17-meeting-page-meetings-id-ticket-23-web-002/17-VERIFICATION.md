---
phase: 17-meeting-page-meetings-id-ticket-23-web-002
verified: 2026-12-06T05:22:48Z
status: passed
score: 16/16 must-haves verified
covered_files:
  - .planning/phases/17-meeting-page-meetings-id-ticket-23-web-002/17-01-PLAN.md
  - .planning/phases/17-meeting-page-meetings-id-ticket-23-web-002/17-01-SUMMARY.md
  - src/mnv/api.py
  - src/mnv/web.py
  - tests/test_web_meeting.py
covered_digest: "v4:sha256:f2d26d2655e44b1e460979a4c2c2b2b229910bf2a8760a676c03982c0b36d8bf"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 17: Meeting page /meetings/<id> (ticket 23, WEB-002) Verification Report

**Phase Goal:** A user opens `/meetings/<id>` and sees the meeting title and every utterance with speaker and time, in order, as WEB-002 specifies (openspec/changes/add-web-ui/specs/web/spec.md). The page reuses the API-002 meeting lookup (Phase 12); an unknown id gives a 404 page.
**Verified:** 2026-12-06T05:22:48Z
**Status:** passed
**Re-verification:** No (initial verification)

## Ticket acceptance checks and WEB-002

Numbering follows ticket 23's answers (not the plan's internal "ticket check N" labels).

| # | Check | Verdict | Evidence |
|---|-------|---------|----------|
| 1 | HTML page at `/meetings/<id>` shows the title and every utterance with speaker and time, in order; scenario `/meetings/2026-11-10-product-review` | VERIFIED | Route `src/mnv/api.py:204-213` (`@app.get("/meetings/{meeting_id}", response_class=HTMLResponse)`). Renderer `src/mnv/web.py:41-53` puts the title in `<title>` and `<h1>` and one `li` per utterance in list order. Live run (below): 200, `text/html; charset=utf-8`, title and h1 `Product review — 2026-11-10`, 9 `li` items, 00:00:03 Lena through 00:02:52 Lena, the same order as `data/2026-11-10-product-review.txt`. Test `tests/test_web_meeting.py::test_meeting_page_shows_title_and_every_utterance_in_order` (line 101; the parser at lines 38-94 builds title, h1 and utterances from the real elements) compares the parsed page with `read_transcript(...)` and the 9 exact times: PASSED. Order edge cases: `test_utterances_keep_transcript_order_not_time_order`, `test_same_second_utterances_stay_separate_in_file_order`: PASSED. |
| 2 | Data comes from the API-002 lookup (GET /api/meetings/<id>, `src/mnv/api.py`); no second data source | VERIFIED | `_load_meeting(index_dir, meeting_id)` at `src/mnv/api.py:151-179` is the one lookup. `api_meeting` (`api.py:200-202`) and `meeting_page` (`api.py:204-207`) both call it (`grep -c "_load_meeting(index_dir, meeting_id)"` = 2). `web.py` imports only `html.escape` (`web.py:7`) and reads no data. Test `test_meeting_page_shows_the_meeting_api_data` (line 135, 3 meeting ids) asserts the page title and every (start_seconds, time, speaker, text) equal the JSON from `/api/meetings/<id>`: 3 PASSED. Live run: every API utterance's `time` + `speaker` span found in the page. The API contract is unchanged: `git diff --quiet 5f99e64 -- tests/test_api_meeting.py tests/test_api.py ...` exit 0; `tests/test_api_meeting.py` collects 18 tests, all pass. |
| 3 | Meeting is chosen by URL id only; no meeting list page | VERIFIED | Live route list: `['/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc', '/api/search', '/api/meetings/{meeting_id}', '/meetings/{meeting_id}']`. There is exactly one `/meetings/` route, with a plain path parameter. Live run: `GET /meetings` gives 404, `GET /meetings/` gives 404 (no list page). |
| 4 | Each line shows speaker, time as hh:mm:ss, and text; whole transcript on one page, no pagination | VERIFIED | `web.py:45-49`: each `li` has `span.time` (from API-002 `format_time`, hh:mm:ss), `span.speaker`, `span.text`, all escaped. The route takes no page or limit parameters (`api.py:205`) and renders the whole `utterances` list. Test `test_long_meeting_is_shown_whole_on_one_page` (line 345): 300 utterances in one response, a 610-character text shown whole, last time `00:34:53`: PASSED. Past-the-hour time `01:02:05` checked in `test_utterances_keep_transcript_order_not_time_order`: PASSED. Whitespace is kept: `test_meeting_page_preserves_internal_whitespace`: PASSED. |
| 5 | Unknown id gives a 404 page; no login; no loading state; WEB-003 scroll/highlight out of scope | VERIFIED | `api.py:208-212` turns the helper's 404 into `render_not_found(MEETING_NOT_FOUND)` with status 404 (HTML, the id is never echoed). Live run: `GET /meetings/no-such-meeting` gives 404, `text/html; charset=utf-8`, `<h1>Not found</h1><p class="message">meeting not found</p>`. Test `test_unknown_meeting_returns_html_404` (3 ids: unknown, `.txt` suffix, markup id): PASSED. No login: the route has no dependency or auth (`grep -iE "Depends|auth" src/mnv/api.py src/mnv/web.py` finds nothing), the scenario test asserts there is no `form`, and the live request carries no credentials. No loading state: the page is server-rendered in the first response, and `web.py` has no `<script` (grep finds nothing). WEB-003 is not built: no scroll, highlight or `location.hash` code (grep finds nothing). `data-seconds` on each `li` (`web.py:45`) is an inert attribute with no behaviour. |
| WEB-002 | WEB-002 Meeting view page — openspec/changes/add-web-ui/specs/web/spec.md (full text and scenario there) | SATISFIED | Checks 1, 2 and 4 together, checked against the spec's requirement and scenario. `.planning/REQUIREMENTS.md:8` marks WEB-002 done. Phase 17 maps only WEB-002 (ROADMAP Phase 17 `Requirements: WEB-002`; PLAN frontmatter `requirements: [WEB-002]`). WEB-001 and WEB-003 stay open for their own tickets. |

## Goal Achievement

### Observable Truths (PLAN must_haves)

| # | Truth (short) | Status | Evidence |
|---|---------------|--------|----------|
| 1 | WEB-002 scenario: 200 HTML, title/h1, 9 utterances in file order with exact times, no form | VERIFIED | `test_meeting_page_shows_title_and_every_utterance_in_order` PASSED; live output below |
| 2 | One data source: page equals `/api/meetings/<id>` for 3 meetings; `_load_meeting(index_dir, meeting_id)` used twice; API tests unchanged | VERIFIED | `test_meeting_page_shows_the_meeting_api_data` x3 PASSED; grep count 2; guarded diff exit 0; 18 API meeting tests collected and passing |
| 3 | Picked by URL only: one `/meetings/{meeting_id}` route, no list page | VERIFIED | Live route list; `/meetings` and `/meetings/` give 404 |
| 4 | Unknown id: HTML 404, fixed message, id never echoed (3 ids) | VERIFIED | `test_unknown_meeting_returns_html_404` x3 PASSED; live output below |
| 5 | Index unavailable: HTML 503, fixed message, no Errno, Traceback or path (5 states) | VERIFIED | `test_index_unavailable_returns_html_503` x5 PASSED; `api.py:212` |
| 6 | API errors stay JSON | VERIFIED | `tests/test_api_meeting.py` unchanged since 5f99e64 and passing; the HTML conversion happens only inside `meeting_page` (`api.py:206-212`) |
| 7 | Markup in title, speaker and text is shown as text | VERIFIED | `test_transcript_markup_is_shown_as_text` (line 192; asserts no raw `<script>`/`<b>`/`<i>`, escaped forms present, parsed values equal the raw transcript) PASSED; every value goes through `escape` (`web.py:33,46-48,52`) |
| 8 | Escaping through the title fallback | VERIFIED | `test_meeting_id_in_fallback_title_is_escaped` (line 223) PASSED |
| 9 | Title fallback to meeting id (.vtt, .txt without `#`, bare `#`) | VERIFIED | `test_title_falls_back_to_meeting_id` (line 239) x3 PASSED; fallback in shared lookup `api.py:173` |
| 10 | Transcript order, not time order; time past the hour | VERIFIED | `test_utterances_keep_transcript_order_not_time_order` (line 257; .txt and .vtt out-of-clock order kept; `(3725, "01:02:05", ...)`) PASSED |
| 11 | Same-second utterances stay separate | VERIFIED | `test_same_second_utterances_stay_separate_in_file_order` (line 290) PASSED |
| 12 | Title-only meeting: 200, no lines | VERIFIED | `test_title_only_meeting_shows_no_lines` (line 312) PASSED |
| 13 | Whole transcript, text in full (300 lines, 610 chars) | VERIFIED | `test_long_meeting_is_shown_whole_on_one_page` PASSED |
| 14 | Nothing external | VERIFIED | `test_meeting_page_loads_nothing_external` PASSED |
| 15 | No dependency or contract change | VERIFIED | `git diff --quiet 5f99e64 -- pyproject.toml uv.lock tests/test_api_meeting.py tests/test_api.py src/mnv/search.py src/mnv/index.py src/mnv/ingest.py src/mnv/cli.py openspec/` exit 0 |
| 16 | Plan gate: web tests pass, full suite 0 failed, ruff clean, `uv sync --locked` exit 0 | VERIFIED (count deviation noted) | `uv run pytest -q`: 262 passed. `uv run pytest tests/test_web_meeting.py -v`: 23 passed. `uv run ruff check .`: All checks passed!. `uv sync --locked`: exit 0, tree clean afterwards. The plan said 22 web tests and the SUMMARY said 261 in total. The extra test is `test_meeting_page_preserves_internal_whitespace`, added by review fix commit 1cbd15d (WR-02, transcript whitespace). `git diff dc9a817 HEAD -- tests/` shows only added tests and added assertions; no test was removed or weakened. |

**Score:** 16/16 truths verified (0 present but behavior-unverified)

### Prohibitions (test tier, PLAN must_haves.prohibitions)

| Prohibition | Status | Enforcement evidence |
|-------------|--------|----------------------|
| MUST NOT shorten, summarize or reword utterance text | VERIFIED (enforced by a test) | `web.py:48` renders `escape(u["text"])` with no truncation. `test_long_meeting_is_shown_whole_on_one_page` asserts the 610-character text is whole, ending in ` end`, and every text equals the transcript: PASSED. `test_meeting_page_shows_the_meeting_api_data` asserts the text equals the API text: PASSED. |
| MUST NOT make the browser fetch anything when a transcript is viewed | VERIFIED (enforced by a test) | `web.py` uses inline `<style>` only, with no `url(` or `@import`. `test_meeting_page_loads_nothing_external` checks for no resource elements, no `script[src]`, no `://` or `//` attribute values, and no `url(` or `@import`: PASSED. The live page output below confirms this. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/web.py` | Escaped HTML renderers for the meeting, 404 and 503 pages | VERIFIED | `verify.artifacts`: passed. Imported by `api.py:16` and used at `api.py:211-213` |
| `src/mnv/api.py` | Shared `_load_meeting` plus the page route | VERIFIED | `verify.artifacts`: passed. Route at `api.py:204` |
| `tests/test_web_meeting.py` | WEB-002 page tests | VERIFIED | `verify.artifacts`: passed. 23 tests, all passing |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `src/mnv/api.py` | `src/mnv/web.py` | `from mnv.web import render_meeting, render_not_found, render_unavailable` (`api.py:16`) | WIRED |
| `src/mnv/api.py` | `src/mnv/search.py` | `_load_meeting` calls `load_index(index_dir)` per request (`api.py:154`) | WIRED |
| `tests/test_web_meeting.py` | `src/mnv/api.py` | `TestClient(create_app(...))` over an index built from `data/` | WIRED |
| `tests/test_web_meeting.py` | `data/2026-11-10-product-review.txt` | scenario test compares with `read_transcript` of this file | WIRED |

`gsd-tools query verify.key-links`: all_verified true, 4/4.

### Data-Flow Trace (Level 4)

| Artifact | Data variable | Source | Real data | Status |
|----------|---------------|--------|-----------|--------|
| `render_meeting` | `meeting["title"]`, `meeting["utterances"]` | `_load_meeting` reads `index.json` through `load_index` on each request (`api.py:154-175`) | Yes. The live run shows the 9 real utterances from `data/` | FLOWING |

### Behavioral Spot-Checks

The route was exercised against an index built from `data/`. It was run with `uv run python <script>` from the repo root. Below is a shortened copy of the script; the run also printed the full HTML bodies and the content types shown in the table:

```python
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from mnv.index import index_folder
from mnv.api import create_app
d = Path(tempfile.mkdtemp())
index_folder(Path("data"), d / "index")
c = TestClient(create_app(d / "index"))
r = c.get("/meetings/2026-11-10-product-review")
api = c.get("/api/meetings/2026-11-10-product-review").json()
for u in api["utterances"]:
    assert f'<span class="time">{u["time"]}</span> <span class="speaker">{u["speaker"]}</span>' in r.text
r2 = c.get("/meetings/no-such-meeting")
print(c.get("/meetings").status_code, c.get("/meetings/").status_code)
print([getattr(rt, "path", None) for rt in c.app.routes])
```

| Behavior | Result | Status |
|----------|--------|--------|
| Scenario page | `200 text/html; charset=utf-8`; `<title>` and `<h1>` read `Product review — 2026-11-10`; 9 `li.utterance` from `00:00:03 Lena Let&#x27;s review the search feature demo...` to `00:02:52 Lena Decision: remove the banner this week...` in file order | PASS |
| Page matches API-002 | API title `Product review — 2026-11-10`, n=9; all 9 time+speaker spans found in the page | PASS |
| Unknown id | `404 text/html; charset=utf-8`; body `<h1>Not found</h1>` / `<p class="message">meeting not found</p>`; the id is not in the body | PASS |
| No list page | `/meetings` gives 404; `/meetings/` gives 404 | PASS |
| Route set | only `/meetings/{meeting_id}` under `/meetings/` | PASS |
| Full suite | `uv run pytest`: 262 passed in 0.91s | PASS |
| Lint | `uv run ruff check .`: All checks passed! | PASS |
| Locked deps | `uv sync --locked`: exit 0; `git status --short` clean | PASS |

### Probe Execution

Step 7c: SKIPPED. No `probe-*.sh` is declared in the phase files, and this is not a migration or tooling phase.

### Requirements Coverage

| Requirement | Source plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-002 | 17-01-PLAN.md | Meeting view page (openspec/changes/add-web-ui/specs/web/spec.md) | SATISFIED | See the acceptance table above. No orphaned requirements: the ROADMAP Phase 17 entry lists only WEB-002, and no other requirement names this phase. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | `grep -E "TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER"` on `web.py`, `api.py` and `test_web_meeting.py` finds nothing | - | - |

Info (does not affect status):
- The project has no command that starts a web server. There is no `mnv serve`, and uvicorn is not installed (`uv run python -c "import uvicorn"` gives `ModuleNotFoundError: No module named 'uvicorn'`). To open the page in a browser, a person must first add an ASGI server, for example `uvicorn --factory mnv.api:create_app`. This predates Phase 17 (the API-001 and API-002 routes are in the same position), and ticket 23 does not ask for a launcher. It matters for the later PRC-001 screenshot step. If a launcher is wanted, it belongs in a new ticket.
- Code review (17-REVIEW-DISPOSITION.md) has 2 warnings, both fixed (WR-01 long-token wrapping, WR-02 whitespace), 0 open.

### Human Verification Required

None for this phase. The only manual item in 17-VALIDATION.md is the PR screenshot (PRC-001, the PR screenshot rule). The task puts it in the later ship and ui-check steps, so it is not part of this verification. The PLAN has no `<human-check>` blocks.

### Gaps Summary

No gaps. The page at `/meetings/<id>` is served from the same `_load_meeting` lookup as `GET /api/meetings/<id>`. It shows the title and every utterance (hh:mm:ss time, speaker, full text) in transcript order on one page. An unknown id gives an HTML 404 page. There is no login, no script and no external asset. All 5 ticket checks and WEB-002 are confirmed by passing tests and by a live TestClient run against the sample data.

---

_Verified: 2026-12-06T05:22:48Z_
_Verifier: Claude (gsd-verifier)_
