---
phase: 14-search-page-ticket-22-web-001
verified: 2026-12-06T05:02:32Z
status: passed
score: 13/13 must-haves verified (prohibitions 5/5, P5 by override)
covered_files:
  - .planning/phases/14-search-page-ticket-22-web-001/14-01-PLAN.md
  - .planning/phases/14-search-page-ticket-22-web-001/14-01-SUMMARY.md
  - src/mnv/api.py
  - tests/test_web.py
covered_digest: "v4:sha256:74e5946ba9ba394b63128594327b5527bf3b3ebeca350f4818c3ce3620db7c5b"
behavior_unverified: 0
overrides_applied: 1
overrides:
  - must_have: "MUST NOT add a `k` or any other parameter to the page; the page uses DEFAULT_K (D-06; CLAUDE.md do only what the ticket asks)"
    reason: "Accepted by a person with write access in ticket 22 comment 13 (verbatim: \"Accepted, SashaMarchuk: prohibition P5 (no `k` parameter on the page) holds on the verifier's observation (index_page takes only q; /?q=the&k=1 lists the same results as /?q=the). No extra test needed. Verify can pass.\"). The verifier re-confirmed the observation at HEAD ea6d93f before recording this override: the `/` route endpoint index_page has the parameter list ['q'] and FastAPI registers only the query parameter q; on a real index built from data/, `/?q=the&k=1` and `/?q=the` return identical bodies with the same 4 results, while `/api/search?q=the&k=1` returns 1, so a honoured k would have changed the page. accepted_at is the recording time: the harness copy of ticket 22 shows no timestamp for comment 13."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06T05:02:32Z"
re_verification:
  previous_status: human_needed
  previous_score: "12/12 must-haves verified (1 prohibition flagged)"
  gaps_closed:
    - "Prohibition P5 (MUST NOT add a `k` or any other parameter to the page): resolved by the override from ticket 22 comment 13, after fresh re-confirmation of the observation"
  gaps_remaining: []
  regressions: []
---

# Phase 14: Search page (ticket 22, WEB-001) Verification Report

**Phase Goal:** A person can search the transcripts from an HTML page at `/` in the existing FastAPI app. The page shows cited results, or a clear message when nothing matches. Requirement: WEB-001 (text in openspec/changes/add-web-ui/specs/web/spec.md).
**Verified:** 2026-12-06T05:02:32Z
**Status:** passed
**Re-verification:** Yes. The previous status was `human_needed`, with one item: prohibition P5.

All 7 ticket acceptance checks hold, with fresh evidence from this run. The only previous open item was P5 (the page must not take a `k` result-count parameter). P5 is now resolved. A person with write access accepted it in ticket 22 comment 13. Before recording that override, the verifier re-confirmed the observation in the current code. No product code or test changed since the previous verification. The covered-files digest is identical, and `git diff 2264c59 HEAD -- src tests pyproject.toml uv.lock` is empty.

## Sources read

- `openspec/changes/add-web-ui/specs/web/spec.md` (WEB-001), `proposal.md`. The change has no `design.md`. `14-CONTEXT.md` records the same fact.
- `14-01-PLAN.md`, `14-CONTEXT.md`, the previous `14-VERIFICATION.md`.
- Ticket 22 data in the harness copy (`orch/22/ticket.txt`). Comment 13 is the acceptance. Comments 14 to 16 come after it and do not withdraw or narrow it. Comment 16 (working brief) restates the rule: "The page takes only the `q` parameter ... `/?q=the&k=1` lists the same results as `/?q=the`".

## How the evidence was produced (this run)

- `uv run pytest -q`: `260 passed in 0.83s`. `uv run pytest -q tests/test_web.py`: `21 passed`. `uv run pytest -q tests/test_api.py tests/test_api_meeting.py`: `76 passed`.
- `uv run ruff check .`: `All checks passed!`
- Real index: a script in the scratchpad dir `rv14` called `index_folder(<repo>/data, <scratch>/rv14/index)`. It reported `num_meetings: 3` and `num_chunks: 4`, and it wrote `index.json` in the scratch dir only.
- In-process: the same script ran `TestClient(create_app(<scratch>/rv14/index))` and parsed every page with `html.parser`. No server was started this run. The uvicorn/curl run from the previous verification is not reused as evidence here.
- After the run: `git status --short` was empty, and `ls index` at the repo root gave "No such file or directory".

## Goal Achievement

### Observable Truths

ROADMAP phase 14 has no success-criteria list. Truths 1 to 7 are the ticket acceptance checks, numbered as in this re-verification request. Truths 8 to 13 are the plan-only must-haves from `14-01-PLAN.md` that the 7 checks do not already cover. The plan gate (260 passed, ruff clean) is merged into truth 7.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `GET /` with no query → HTTP 200 HTML with the search form | ✓ VERIFIED | TestClient: `200 text/html; charset=utf-8`. Parsed: one form `{'method': 'get', 'action': '/'}`, one input `{'type': 'search', 'name': 'q', 'value': ''}`, one button `{'type': 'submit'}`, no message, 0 results. `test_root_shows_search_form` passes. |
| 2 | `/?q=` and a blank-space query → HTTP 200, plain page, no message | ✓ VERIFIED | `/?q=` and `/?q=%20%20%20` each give `200 text/html`, the same form, input value `''`, message `[]`, 0 results. `test_blank_query_shows_empty_page` passes in all 4 collected cases (`missing`, `empty`, `spaces`, `tabs_newlines`); it runs with no index on disk. |
| 3 | A term with known matches (`status page`) → each result shows meeting title, speaker, hh:mm:ss time and snippet | ✓ VERIFIED | `/?q=status%20page` gives 200 and 2 results. Every result has all 4 fields, and the time matches `\d\d:\d\d:\d\d`. Result 1: `2026-11-17-incident-retro`, `Priya`, `00:00:04`, "This is the retro for the outage on November 15th...". Result 2: `Product review — 2026-11-10`, `Lena`, `00:00:03`, snippet. `/api/search?q=status page` gives the same titles, speakers and times in the same order. All 4 results of `/?q=the` also pass the 4-field check. The WEB-001 scenario holds. |
| 4 | A term with no matches → "No matches found.", HTTP 200 | ✓ VERIFIED | `/?q=zzzznomatch` gives 200, message `['No matches found.']`, 0 results. `test_no_match_shows_message[unknown_word]` and `[punctuation_only]` pass. |
| 5 | Missing or damaged index → HTTP 503 with the `mnv index` message, the same as the API | ✓ VERIFIED | Index file moved away: page `503 text/html`, message `the search index is missing or unreadable; build it with: mnv index <folder>`. API: `503 {'detail': <same text>}`. Index file replaced with `{not json`: the same page 503 and the same API 503. Page message equals API detail: `True`. No `Errno`, scratch path or `Traceback` in either page (`leak: False`). After restoring the file, the page gave 200 again. `test_unavailable_index_returns_503` passes in all 6 collected cases (`missing_file`, `index_path_is_a_folder`, `not_json`, `invalid_utf8`, `json_null`, `transcript_marker`). |
| 6 | `/?q=the&k=1` lists the same results as `/?q=the` | ✓ VERIFIED | Both give 200 and 4 results. The bodies are byte-identical (`same body: True`), and so are the parsed results. Control: `/api/search?q=the&k=1` returns 1 result, so the page would have shown 1 if it honoured `k`. `index_page` parameters: `['q']`. Route query parameters registered by FastAPI: `['q']`. |
| 7 | `uv run pytest` passes and `uv run ruff check .` is clean | ✓ VERIFIED | `260 passed in 0.83s`; `All checks passed!` |
| 8 | The page is in the existing FastAPI app (one `FastAPI(`) and reuses the API search code | ✓ VERIFIED | `grep -rn "FastAPI(" src` gives one hit: `src/mnv/api.py:215: app = FastAPI(title="mnv API")`. `@app.get("/")` `index_page` is in the same `create_app` as `/api/search`. Both routes call `_search_results` (`load_index`, `_index_titles`, `search`, `result_fields`) and catch the same `_INDEX_ERRORS` tuple. `verify.key-links` gives 3/3. |
| 9 | Transcript text and the echoed query are HTML-escaped (D-09) | ✓ VERIFIED | `test_transcript_text_is_escaped`, `test_query_is_echoed_into_input[plain_words]` and `[attribute_breakout]` PASSED (named run). The code uses `html.escape` on title, speaker, time, snippet and message, and `escape(q, quote=True)` on the input value. |
| 10 | At most 5 results, best first (D-06) | ✓ VERIFIED | `test_at_most_five_results` PASSED. The route passes `DEFAULT_K` (5). |
| 11 | Results are not links (D-15) | ✓ VERIFIED | `test_results_have_no_links` PASSED. The P3 guard greps on non-comment lines of `src/mnv/api.py` give 0 for `<a `. |
| 12 | The API is unchanged; `/api/search` and `/` share `_search_results` and `_INDEX_ERRORS` | ✓ VERIFIED | `git diff --quiet b8bc22a -- tests/test_api.py tests/test_api_meeting.py` gives `API_TESTS_UNCHANGED`. Those tests: `76 passed`. The shared helper and tuple were read in `src/mnv/api.py`. |
| 13 | No new dependency; CLI, search and index code unchanged | ✓ VERIFIED | `git diff --quiet b8bc22a -- pyproject.toml uv.lock tests/test_api.py tests/test_api_meeting.py src/mnv/cli.py src/mnv/search.py src/mnv/index.py openspec/` gives `PROHIBITIONS_CLEAN`. Outside `.planning/`, `git diff --name-only b8bc22a..HEAD` lists only `src/mnv/api.py` and `tests/test_web.py`. |

**Score:** 13/13 truths verified (0 present but behaviour-unverified). The prohibitions are scored separately below: 5/5, with P5 passed by override (`overrides_applied: 1`).

### Advisory (New Scope, Unevidenced)

None. Step 7 found no new-scope concern in this re-verification.

### Prohibitions (plan `must_haves.prohibitions`, all `verification: test`)

| # | Prohibition | Disposition | Enforcement evidence |
|---|-------------|-------------|----------------------|
| P1 | MUST NOT add or change a dependency | ✓ verified | `git diff --quiet b8bc22a -- pyproject.toml uv.lock` exits 0 |
| P2 | MUST NOT edit test_api.py, test_api_meeting.py, cli.py, search.py, index.py or openspec/ | ✓ verified | the same `git diff --quiet` exits 0 |
| P3 | MUST NOT render links, JavaScript, external stylesheets or external scripts | ✓ verified | Plan-declared guard commands (14-01-PLAN.md lines 217, 218, 219, 279, 280), re-run as written this session (`grep -v '^[[:space:]]*#' src/mnv/api.py \| grep -c...`): `<script` 0, `https?://` 0, `debug=` 0, `<a ` 0. Extra check by the verifier: `<link` 0. Test `test_results_have_no_links` PASSED. |
| P4 | MUST NOT put exception text, a path or an OS error into any page | ✓ verified | `test_unavailable_index_returns_503` (6 cases) passes. In this run's missing and damaged checks, `leak: False`. |
| P5 | MUST NOT add a `k` or any other parameter to the page | ✓ PASSED (override) | Override: accepted by SashaMarchuk in ticket 22 comment 13 and recorded at 2026-12-06T05:02:32Z. The observation was re-confirmed first: `index_page` params `['q']`, route query params `['q']`, `/?q=the&k=1` byte-identical to `/?q=the` (4 results each), API control with `k=1` returns 1. The repo still has no test that sends `k` to `/`. The person decided that none is needed ("No extra test needed"). |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/api.py` | GET / route, shared `_search_results`, `_INDEX_ERRORS`, escaped rendering | ✓ VERIFIED | `verify.artifacts`: passed, no issues. Substantive and served by `create_app`. |
| `tests/test_web.py` | WEB-001 page tests | ✓ VERIFIED | `verify.artifacts`: passed. 21 tests, all passing, over a real index from `data/`. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `src/mnv/api.py` | `src/mnv/search.py` | `_search_results` calls `load_index`, `_index_titles`, `search`, `result_fields`; both routes call it | WIRED (`verify.key-links` 3/3, all_verified true) |
| `tests/test_web.py` | `src/mnv/api.py` | `TestClient(create_app(...))` over an index built from `data/` | WIRED |
| `tests/test_web.py` | `data/2026-11-17-incident-retro.vtt` | the `status page` scenario | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `index_page` results | title, speaker, time, snippet | `load_index(index_dir)`, then BM25 `search()` over the saved `index.json` | Yes. The real index from `data/` gives the incident-retro and product-review hits, the same as `/api/search`. | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Checks 1 to 6 | `uv run --project <repo> python rv14/check.py` (TestClient on a scratch index) | All values as in truths 1 to 6 | ✓ PASS |
| Full suite and lint | `uv run pytest -q`; `uv run ruff check .` | 260 passed; All checks passed! | ✓ PASS |
| Named tests | `uv run pytest -v tests/test_web.py -k "escaped or echoed or at_most_five or no_links"` | 5 passed | ✓ PASS |
| API regression | `uv run pytest -q tests/test_api.py tests/test_api_meeting.py` | 76 passed | ✓ PASS |

### Probe Execution

No probes are declared in the PLAN or SUMMARY, and no `scripts/*/tests/probe-*.sh` exists. Step 7c is not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-001 | 14-01-PLAN.md | Search page (openspec/changes/add-web-ui/specs/web/spec.md) | ✓ SATISFIED | Truths 1 to 6 and 8. The spec scenario (`status page` lists an incident-retro result with speaker and time) holds against a real index. |

No orphaned requirements. WEB-002 and WEB-003 are out of scope for this phase (D-15: results are not links).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | `grep -n -E "TBD\|FIXME\|XXX\|TODO\|HACK"` on `src/mnv/api.py` and `tests/test_web.py` returns nothing | - | - |

### Human Verification Required

None. The plan has no `<human-check>` blocks. The only previous item (P5) is resolved by the override above.

### Handoff (not counted here)

Ticket 22 comment 13 says: "Remember the screenshot in the PR (PRC-001)". The working brief (comment 16) also asks for a browser check end to end and for that screenshot. Both belong to the later UI-check and ship steps (D-16, PRC-001, `14-01-PLAN.md` line 88), not to this phase's verification. They are not counted as gaps here. This run did not open a browser.

### Gaps Summary

No gaps. Every ticket acceptance check and every plan truth holds against the current HEAD. All 5 prohibitions are satisfied: P1 to P4 by tests or guard commands, and P5 by the accepted override, which this run re-confirmed.

---

_Verified: 2026-12-06T05:02:32Z_
_Verifier: Claude (gsd-verifier)_
