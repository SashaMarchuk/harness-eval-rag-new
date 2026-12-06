---
phase: 14-search-page-ticket-22-web-001
verified: 2026-12-06T04:41:24Z
status: human_needed
score: 12/12 must-haves verified
covered_files:
  - .planning/phases/14-search-page-ticket-22-web-001/14-01-PLAN.md
  - .planning/phases/14-search-page-ticket-22-web-001/14-01-SUMMARY.md
  - src/mnv/api.py
  - tests/test_web.py
covered_digest: "v4:sha256:74e5946ba9ba394b63128594327b5527bf3b3ebeca350f4818c3ce3620db7c5b"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Resolve flagged test-tier prohibition 'MUST NOT add a `k` or any other parameter to the page'. Either accept the verifier's observed evidence, or add a test such as `GET /?q=alpha&k=1` on the 25-chunk index still showing 5 results."
    expected: "The page ignores `k` and always uses DEFAULT_K (5). Observed over real HTTP: `/?q=the&k=1` and `/?q=the` both list 4 results (all matches in data/). `index_page` has only a `q` parameter."
    why_human: "The plan marks this prohibition `verification: test`, but no test in tests/test_web.py sends `k` to the page. A test-tier prohibition with no test in the repo is flagged, not passed."
  - test: "Resolve flagged test-tier prohibition 'MUST NOT render links, JavaScript, external stylesheets or external scripts'. The anchor and script parts are tested. The external-stylesheet part (`<link>`, `src=`, `http://`) has no test. Either accept the verifier's evidence or add a test."
    expected: "No `<link`, `<script`, `<a `, `src=`, `href=` or `http(s)://` appears in any rendered state. Observed over real HTTP for `/`, `/?q=status+page` and `/?q=zzqx`: zero hits. The source `src/mnv/api.py` has none of these literals in its HTML."
    why_human: "Only `tags['a'] == 0` (test_results_have_no_links) and `tags['script'] == 0` (escaping tests) are asserted. Nothing asserts the absence of external stylesheets."
---

# Phase 14: Search page (ticket 22, WEB-001) Verification Report

**Phase Goal:** A person can search the transcripts from an HTML page at `/` in the existing FastAPI app and see cited results or a clear message when nothing matches. Requirement: WEB-001 (text in openspec/changes/add-web-ui/specs/web/spec.md).
**Verified:** 2026-12-06T04:41:24Z
**Status:** human_needed
**Re-verification:** No. This is the first verification.

All 7 ticket acceptance checks are met with command evidence. The full suite passes (260) and ruff is clean. The status is `human_needed` for one reason only. Two of the plan's five test-tier prohibitions have no test in the repo. The verifier observed the right behaviour for both, but the fail-closed rule does not allow them to pass on that alone. A person can accept the evidence or ask for the two small tests.

## How the evidence was produced

- `uv run pytest`: `260 passed in 1.02s`. `uv run pytest tests/test_web.py`: `21 passed`.
- `uv run ruff check .`: `All checks passed!`
- Real index: in the scratchpad dir `e2e14`, `uv run --project <repo> mnv index <repo>/data` printed `meetings: 3`, `chunks: 4`, `saved: index/index.json`. (The exit code 1 of that shell call came from a later `ls <repo>/index`. That `ls` confirmed no `index/` folder exists at the repo root. It was not from `mnv index`.)
- In-process: a script ran `TestClient(create_app(<scratch>/index))` against that real index.
- Real HTTP: uvicorn 0.55.0 from the local uv cache (`uv run --offline --with uvicorn`, an ephemeral environment; `pyproject.toml` and `uv.lock` untouched). A launcher wrote its own PID (84247), then served `create_app(<scratch>/index)` on 127.0.0.1:60632. Every check below was sent with `curl`. The server was stopped with `kill 84247`, and afterwards the port refused connections. `git status --short` was empty afterwards and no `index/` folder appeared at the repo root.

## Goal Achievement

### Observable Truths

ROADMAP phase 14 has no success-criteria list. The truths are the 7 ticket acceptance checks plus the plan-only must-haves from `14-01-PLAN.md` (deduplicated).

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Ticket check 1: `GET /` returns HTTP 200 HTML with a search input and a submit control | ✓ VERIFIED | curl: `HTTP/1.1 200 OK`, `content-type: text/html; charset=utf-8`, `<form method="get" action="/">`, `<input type="search" id="q" name="q" value="">`, `<button type="submit">Search</button>`. Test `test_root_shows_search_form` passes. |
| 2 | Ticket check 2: `status page` lists 2026-11-17-incident-retro; each result shows title, speaker, `hh:mm:ss` time and snippet | ✓ VERIFIED | curl `/?q=status+page` gives HTTP 200 and 2 results. Result 1: title `2026-11-17-incident-retro`, speaker `Priya`, time `00:00:04`, snippet "This is the retro for the outage on November 15th...". Result 2: `Product review — 2026-11-10`, `Lena`, `00:00:03`, snippet. The in-process run checked every result: all four fields present and time matches `\d\d:\d\d:\d\d` (`all4=True` for both). Tests `test_scenario_status_page_lists_incident_retro`, `test_form_submission_end_to_end` and `test_each_result_shows_title_speaker_time_snippet` pass. |
| 3 | Ticket check 3: a query with no matches shows `No matches found.` | ✓ VERIFIED | curl `/?q=zzqxnonexistentword` gives HTTP 200 and `<p class="message">No matches found.</p>`, with 0 result items. `test_no_match_shows_message[unknown_word]` and `[punctuation_only]` pass. |
| 4 | Ticket check 4: a blank or empty query gives the plain page with a search box, no message, HTTP 200 | ✓ VERIFIED | curl `/?q=` gives HTTP 200. `/?q=+++` has 0 `message` or `results` elements. In-process: `q=''` and `q='   '` both give HTTP 200, message present False, results present False, input present True. `test_blank_query_shows_empty_page` (4 cases) passes and checks that the index is never read. |
| 5 | Ticket check 5: a missing or damaged index gives the short "run `mnv index`" message with HTTP 503, the same as the API | ✓ VERIFIED | Index file moved away: page `HTTP/1.1 503 Service Unavailable` with `<p class="message">the search index is missing or unreadable; build it with: mnv index &lt;folder&gt;</p>`. API: `503 {"detail":"the search index is missing or unreadable; build it with: mnv index <folder>"}`. Index file replaced with `{not json`: the same 503 page and the same API 503. `grep -c "Errno\|<scratch path>\|Traceback"` on the page gave `0`. After the file was restored the page returned 200 again. `test_unavailable_index_returns_503` (6 damage kinds) passes. Both routes catch the same `_INDEX_ERRORS` tuple and show the same `INDEX_UNAVAILABLE` constant. |
| 6 | Ticket check 6: the page lives in the existing FastAPI app from ticket 20 and reuses its search code; no second app, no mocked API | ✓ VERIFIED | `grep -rn "FastAPI(" src` gives one hit: `src/mnv/api.py:215: app = FastAPI(title="mnv API")`. `@app.get("/")` is inside the same `create_app` as `/api/search` and `/api/meetings/{id}`. Both search routes call one helper, `_search_results` (load_index, then `_index_titles`, `search` and `result_fields`). `grep -n -i "mock\|monkeypatch\|patch" tests/test_web.py` finds nothing. Over real HTTP, the page results equal the `/api/search?q=status+page` results (same titles, speakers, times and snippets, in the same order). |
| 7 | Ticket check 7: results are HTML-escaped | ✓ VERIFIED | `test_transcript_text_is_escaped` PASSED. It indexes a hostile `.txt` with a `<script>` title, a `<b>` speaker and an `<img onerror>` snippet, then asserts that only the escaped forms are in the body and the parser sees 0 script, img and b elements. Real data over HTTP: the snippet shows `Let&#x27;s`. Query echo over HTTP: `value="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"`. `test_query_is_echoed_into_input[attribute_breakout]` PASSED. The code uses `html.escape` on title, speaker, time, snippet and message, and `escape(q, quote=True)` for the input value. |
| 8 | Plan: the page shows at most 5 results, best first (D-06) | ✓ VERIFIED | `test_at_most_five_results` passes on a 25-chunk index. The route passes `DEFAULT_K` (5). |
| 9 | Plan: results are not links (D-15) | ✓ VERIFIED | `test_results_have_no_links` PASSED. The curl scan of `/`, `/?q=status+page` and `/?q=zzqx` found 0 `<a ` or `href=`. |
| 10 | Plan: the API is unchanged, and `/api/search` and `/` share `_search_results` and `_INDEX_ERRORS` | ✓ VERIFIED | `git diff --quiet b8bc22a -- tests/test_api.py tests/test_api_meeting.py ...` exits 0. The full suite (which includes those API tests) passes. The shared helper and tuple are in `src/mnv/api.py`. |
| 11 | Plan: no new dependency, and the CLI, search and index code are unchanged | ✓ VERIFIED | `git diff --quiet b8bc22a -- pyproject.toml uv.lock tests/test_api.py tests/test_api_meeting.py src/mnv/cli.py src/mnv/search.py src/mnv/index.py openspec/` gives `PROHIBITIONS_CLEAN`. `git diff --name-only b8bc22a..HEAD` lists only `src/mnv/api.py`, `tests/test_web.py` and `.planning/` files. |
| 12 | Plan gate: `uv run pytest` gives 260 passed and ruff is clean | ✓ VERIFIED | `260 passed in 1.02s`; `All checks passed!` |

**Score:** 12/12 truths verified (0 present but behaviour-unverified)

### Prohibitions (plan `must_haves.prohibitions`, all `verification: test`)

| # | Prohibition | Disposition | Enforcement evidence |
|---|-------------|-------------|----------------------|
| P1 | MUST NOT add or change a dependency | ✓ verified | `git diff --quiet b8bc22a -- pyproject.toml uv.lock` exits 0 |
| P2 | MUST NOT edit test_api.py, test_api_meeting.py, cli.py, search.py, index.py or openspec/ | ✓ verified | the same `git diff --quiet` exits 0 |
| P3 | MUST NOT render links, JavaScript, external stylesheets or external scripts | ⚠️ flagged (partial) | Anchors: `test_results_have_no_links`. Script: `tags["script"] == 0` in the escaping tests. External stylesheet or script source: **no test in the repo**. The verifier's curl scan found 0 hits, and the source has no such literal. Needs human resolution. |
| P4 | MUST NOT put exception text, a path or an OS error into any page | ✓ verified | `test_unavailable_index_returns_503` asserts that `Errno`, `SECRET` and the tmp path are absent (6 cases PASSED). The HTTP check found 0 hits. |
| P5 | MUST NOT add a `k` or any other parameter to the page | ⚠️ flagged | **No test in the repo** sends `k` to `/`. Observed: `index_page(q: str \| None = None)` has only `q`. Over HTTP, `/?q=the&k=1` lists 4 results, the same as `/?q=the`. With `k` honoured it would list 1. Needs human resolution. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/api.py` | GET / route, shared `_search_results`, `_INDEX_ERRORS`, escaped rendering | ✓ VERIFIED | `verify.artifacts` passed. The code is substantive (89 added lines, real rendering) and is served by `create_app`. |
| `tests/test_web.py` | WEB-001 page tests | ✓ VERIFIED | `verify.artifacts` passed. 21 tests, all passing, over a real index built from `data/`. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `src/mnv/api.py` | `src/mnv/search.py` | `_search_results` calls `load_index`, `_index_titles`, `search` and `result_fields`; both routes call it | WIRED (`verify.key-links` 3/3) |
| `tests/test_web.py` | `src/mnv/api.py` | `TestClient(create_app(tmp_path / "index"))` over `index_folder(DATA_DIR, ...)` | WIRED |
| `tests/test_web.py` | `data/2026-11-17-incident-retro.vtt` | the `status page` scenario | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `index_page` results | title, speaker, time, snippet | `load_index(index_dir)`, then BM25 `search()` over the saved `index.json` | Yes: the real index from `data/` gives the incident-retro and product-review hits, identical to `/api/search` | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Search form served | `curl -i http://127.0.0.1:60632/` | 200, text/html, form, input `q`, submit button | ✓ PASS |
| Scenario query | `curl '/?q=status+page'` | 200, incident retro first, 4 fields per result | ✓ PASS |
| No match | `curl '/?q=zzqxnonexistentword'` | 200, `No matches found.` | ✓ PASS |
| Blank query | `curl '/?q='`, `curl '/?q=+++'` | 200, no message, no results | ✓ PASS |
| Missing and damaged index | `curl '/?q=status+page'` with the index moved away, then with `{not json` | 503 page and 503 API, same fixed text, no path leak | ✓ PASS |
| Escaped echo | `curl '/?q=%22%3E%3Cscript%3E...'` | `value="&quot;&gt;&lt;script&gt;..."` | ✓ PASS |
| Named tests | `uv run pytest tests/test_web.py::test_transcript_text_is_escaped ... -v` | 10 passed | ✓ PASS |

### Probe Execution

No probes are declared in the PLAN or SUMMARY, and no `scripts/*/tests/probe-*.sh` exists. Step 7c is not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-001 | 14-01-PLAN.md | Search page (openspec/changes/add-web-ui/specs/web/spec.md) | ✓ SATISFIED | Truths 1 to 7. The spec scenario (`status page` lists an incident-retro result with speaker and time) is shown over real HTTP. |

No orphaned requirements. WEB-002 and WEB-003 are mapped to later work and are out of scope here (D-15: results are not links).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | `grep -n -E "TBD\|FIXME\|XXX\|TODO\|HACK"` on `src/mnv/api.py` and `tests/test_web.py` returns nothing | - | - |

ℹ️ Info: the incident retro is a `.vtt` file with no title, so its title shows as the meeting id `2026-11-17-incident-retro`. This is the intended fallback (D-10, the same as API-001), not a stub.

### Human Verification Required

#### 1. Prohibition P5: no `k` on the page

**Test:** Accept the observed evidence, or add a test: `GET /?q=alpha&k=1` on the 25-chunk index still shows 5 results.
**Expected:** The page ignores `k` and always uses 5.
**Why human:** The prohibition is test-tier, but no repo test covers it.

#### 2. Prohibition P3: no external stylesheet or script

**Test:** Accept the observed evidence, or add a test that asserts no `<link`, `src=` or `http` in the rendered page.
**Expected:** Zero such hits in every page state (observed).
**Why human:** Only the anchor and `<script>` parts are tested.

### Handoff (not counted here)

The real-browser check and the PR screenshot (D-16, PRC-001) belong to the harness UI-check step after execution, per `14-01-PLAN.md` line 88 and `14-VALIDATION.md` "Manual-Only Verifications". Real HTTP was covered here with uvicorn and curl. Visual rendering in a browser was not checked. A browser tool was not available in this run.

### Gaps Summary

No gaps. Every ticket acceptance check and every plan truth holds in the code and over real HTTP. The two open items are flagged test-tier prohibitions without repo tests. Their behaviour is correct as observed, so they are human-decision items, not failures.

---

_Verified: 2026-12-06T04:41:24Z_
_Verifier: Claude (gsd-verifier)_
