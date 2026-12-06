---
phase: 13-search-api-ticket-20-api-001
verified: 2026-12-06T03:23:43Z
status: human_needed
score: 27/27 must-haves verified
covered_files:
  - .planning/phases/13-search-api-ticket-20-api-001/13-01-PLAN.md
  - .planning/phases/13-search-api-ticket-20-api-001/13-01-SUMMARY.md
  - .planning/phases/13-search-api-ticket-20-api-001/13-02-PLAN.md
  - .planning/phases/13-search-api-ticket-20-api-001/13-02-SUMMARY.md
  - pyproject.toml
  - src/mnv/api.py
  - src/mnv/index.py
  - src/mnv/search.py
  - tests/test_api.py
  - tests/test_console_script.py
  - tests/test_index.py
  - tests/test_search.py
  - uv.lock
covered_digest: "v4:sha256:30e5d53012b1741a7d96d6fc5025d687f437c6164460bfc1021861c5f9c5c677"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Decide on the 13-02 prohibition 'MUST NOT turn every exception into 503'. Read src/mnv/api.py:154 and the plan list in 13-02-PLAN.md and 13-02-SUMMARY.md:25."
    expected: "Accept the code's caught set (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError), or ask for a regression test that an unexpected error stays a 500."
    why_human: "Test-tier prohibition with no wired test, so it fails closed. The intent holds when observed: a RuntimeError, AttributeError, ZeroDivisionError or IndexError raised inside search() gives 500, not 503. A fuzz of 32,534 damaged-index requests gave only 200 or 503. But the caught set differs from the plan and the SUMMARY (they list AttributeError, ZeroDivisionError and IndexError; the code catches RecursionError and OverflowError instead, after review fix 3cb315f). Nothing pins this behaviour against a regression."
---

# Phase 13: Search API (ticket 20, API-001) Verification Report

**Phase Goal:** Clients can search the saved index over HTTP and get cited results as JSON. Requirement: API-001 (`openspec/changes/add-web-ui/specs/api/spec.md`).
**Verified:** 2026-12-06T03:23:43Z
**Status:** human_needed (every ticket check is verified; one test-tier plan prohibition has no wired test and is flagged)
**Re-verification:** No. This is the initial verification.

## Commands run by the verifier

| Command | Result |
| ------- | ------ |
| `uv run pytest` | `220 passed in 0.65s` (tests/test_api.py alone: 58 collected, 58 passed) |
| `uv run ruff check .` | `All checks passed!` |
| `OPENSPEC_TELEMETRY=0 openspec validate add-web-ui --type change --strict --no-interactive` | `Change 'add-web-ui' is valid`, exit 0 |
| `uv sync --locked` / `uv lock --check` | `Checked 22 packages` / `Resolved 24 packages`, both exit 0 |
| `gsd query verify.artifacts` 13-01 / 13-02 | 7/7 and 4/4 passed, exit 0 |
| `gsd query verify.key-links` 13-01 / 13-02 | 5/5 and 4/4 verified, exit 0 |
| `gsd query verify.commits` (7a88fdc, 08b7911, 7922bbf, 284f200, f463809, 3cb315f, 2399892, 34a8222) | 8/8 valid |
| `grep -rnE 'skip\|xfail\|importorskip' tests/` | No pytest skip or xfail marker. The only hits are test names and strings about skipped transcript lines. |
| `git diff b6aa73b HEAD -- openspec src/mnv/cli.py` | Empty. No openspec edit and no CLI change. |
| `ls index` at the repo root | `No such file or directory`. The tests leave no index behind. |

## Goal Achievement: ticket acceptance checks

| # | Check | Status | Evidence |
| - | ----- | ------ | -------- |
| 1 | GET /api/search returns 200 and a JSON list from the saved index. Each result has meeting id, title, speaker, start seconds, hh:mm:ss time and snippet. | ✓ VERIFIED | `src/mnv/api.py:144-153`: the route loads the index per request (`load_index(index_dir)`) and returns `[result_fields(...)]`. `api.py:36-45` builds exactly the keys `meeting_id`, `title`, `speaker`, `start_seconds`, `time` (`format_time`) and `snippet`. Tests: `test_scenario_charged_twice_finds_weekly_sync_first` (asserts a list) and `test_fields_of_each_result` (exact equality on both items, no extra key). Verifier TestClient run on a fresh sample index gave 200 and keys `['meeting_id','snippet','speaker','start_seconds','time','title']`. |
| 2 | k limits results. The default is 5 and the range is 1..20. k=0, a negative k, k>20 or a non-integer k gives 400 with a short message, not 422 and no clamping. | ✓ VERIFIED | `api.py:17-22,27-33`: `parse_k` returns `DEFAULT_K=5` for a missing k. Anything but 1-9 ASCII digits in 1..20 raises `HTTPException(400, BAD_K)`. The k parameter is typed `str` (`api.py:145`), so FastAPI never returns 422. `api.py:152` passes the limit to `search(index, q, limit)` (`search.py:53,79` `[:limit]`). Tests: `test_k_default_is_5`, `test_k_limits_results[one,seven,twenty,leading_zero]`, `test_k_rejects_bad_values_with_400` (11 cases: zero, negative, above_max, word, empty, underscore, decimal, leading_space, plus_sign, arabic_indic_digit, huge), and `test_bad_k_wins_over_missing_index`. Verifier run: k=0/-1/21/abc/2.5/'' all gave `400 {"detail": "k must be a whole number from 1 to 20"}`. The CLI keeps 5 (`test_default_results_are_a_prefix_of_a_larger_limit`; `cli.py` unchanged). |
| 3 | A missing, empty or whitespace-only q gives 400, not 422. | ✓ VERIFIED | `api.py:145-147`: `q: str \| None = None`. `if q is None or not q.strip()` raises 400 with `BAD_QUERY`. Tests: `test_bad_q_returns_400[missing,empty,spaces,tabs_newlines]`, `test_bad_q_wins_over_missing_index` and `test_bad_q_is_checked_before_k`. Verifier run: missing, `""` and `"   "` all gave `400 {"detail": "q is required and must not be empty"}`. |
| 4 | A valid query with no match gives 200 and an empty list. | ✓ VERIFIED | `search()` returns `[]` when no term scores. The list comprehension at `api.py:153` gives `[]`. Tests: `test_no_match_returns_empty_list[unknown_word,punctuation_only]`. Verifier run: `q=zebra` gave `200 []`. |
| 5 | A meeting without a title returns the meeting id as title, never null or empty. | ✓ VERIFIED | `api.py:40`: `"title": title or hit.meeting_id`, which covers both `None` and `""`. The index stores the raw title (`index.py:64`, `index.py:169`). Tests: `test_title_uses_meeting_id_for_vtt` (`2026-11-17-incident-retro` gives the same title), and `test_title_uses_meeting_id_without_heading[empty_heading,no_heading]`. Verifier run: `q=database connections outage` gave `title: "2026-11-17-incident-retro"`. |
| 6 | With a missing or damaged index, the app still starts. /api/search gives 503 with a short message that names `mnv index`. The error holds no transcript text. | ✓ VERIFIED | `create_app` does not read the disk (`api.py:140-158`). `api.py:154-156` maps SearchError and structural errors to `HTTPException(503, INDEX_UNAVAILABLE)` `from None`. `api.py:16` holds the fixed message `"the search index is missing or unreadable; build it with: mnv index <folder>"`. `_index_titles` (`api.py:60-137`) checks the index before ranking. Tests: `test_app_starts_without_index_and_reports_unavailable` (no folder created), `test_lazy_index_built_after_start_is_served`, `test_unavailable_old_format_index_returns_503`, `test_unavailable_index_returns_503` (24 damage states, each asserting that `Errno`, `SECRET` and the temp path are absent from the body) and `test_invalid_postings_are_detected_also_for_queries_with_no_matches`. Verifier fuzz: 1,076 index paths x 15 replacement values plus key deletion gave 32,534 requests, all 200 or 503 and none 500. A verifier damaged-index run with transcript text gave 503 and the fixed message. |
| 7 | Scenario: q=charged twice on the sample index gives 200, with first result meeting id 2026-11-03-weekly-sync. | ✓ VERIFIED | `test_scenario_charged_twice_finds_weekly_sync_first` passes. A verifier TestClient run against an index freshly built from `data/` gave `200`, first `meeting_id` `2026-11-03-weekly-sync`, title `Weekly sync — 2026-11-03`, speaker `Anna`, `00:00:05`. |
| 8 | Tests exist for each check above. No test is skipped or weakened. The run has no network and no API keys, and it is deterministic. | ✓ VERIFIED | Tests are named per row above. There are no skip or xfail markers. `git diff b6aa73b HEAD -- tests` removes exactly 5 lines: `test_console_script.py:23` (`dependencies == []` becomes `== ["fastapi>=0.165.2"]`) and `test_index.py:75-76,85,90` (rows gain `"title": None`, version 1 becomes 2). Each one is replaced by an exact assertion of the new value, so nothing is weakened. The per-commit check `git log -p b6aa73b..HEAD -- tests` also shows that no test added during the phase was loosened later: the only other removed lines are import lines widened in the same commit, and review fixes 3cb315f and 2399892 only add test lines. `src/mnv/api.py:6-14` imports only stdlib, fastapi and mnv. `grep -rnE 'requests\|urllib\|socket\|API_KEY\|os\.environ\|getenv' src/ tests/test_api.py` has no hit. The tests use the in-process `fastapi.testclient.TestClient`. Ranking is deterministic (ties by chunk index), and `tests/test_cli_index.py` still passes, which covers byte-identical rebuilds. |

**Score:** 8/8 ticket checks verified. No truth is present without behaviour evidence.

## Plan must-haves (13-01, 13-02)

| Truth | Status | Evidence |
| ----- | ------ | -------- |
| 13-01 spec scenario, six fields, title fallback | ✓ VERIFIED | Same as checks 1, 5 and 7. |
| 13-01 title in saved index, version 2 | ✓ VERIFIED | `index.py:20` `FORMAT_VERSION = 2`, `index.py:59-66,169-170`. Tests: `test_meeting_rows_carry_given_titles`, `test_index_folder_saves_transcript_titles` (`["Meeting a", "", None, None]`). |
| 13-01 determinism (IDX-001) | ✓ VERIFIED | `tests/test_cli_index.py` has no diff from the base and passes. |
| 13-01 old index gives 503 | ✓ VERIFIED | `api.py:64-65`. `test_unavailable_old_format_index_returns_503`. |
| 13-01 dependencies | ✓ VERIFIED | `pyproject.toml` deps are `["fastapi>=0.165.2"]`, and the dev group adds `httpx2>=2.18.0`. `uv.lock` sources are `https://pypi.org/simple`. `uv sync --locked` passes. `test_entry_point_declared` asserts the exact list. |
| 13-01 CLI unchanged | ✓ VERIFIED | Empty `git diff` for `src/mnv/cli.py`. The CLI tests pass. |
| 13-01 plan gate "166 passed" / 13-02 gate "209 passed", "14 index states" | ✓ VERIFIED (superseded) | These counts were true at that point in time. Review fixes 3cb315f (validate the index before ranking) and 2399892 (decoding and rendering errors) later raised them to 220 passed and 24 damage states. The re-review (`13-REVIEW.md`) is `status: clean`. |
| 13-01 edge encoding, empty and ordering | ✓ VERIFIED | `test_fields_of_each_result` (U+2014, order), `test_title_uses_meeting_id_without_heading[empty_heading]`. |
| 13-01 edge concurrency (`verification: backstop`) | ✓ VERIFIED (directly observed) | The verifier probe wrapped `os.replace` inside `save_index` and fired a request at the swap point. Before the swap: `200 ['2026-11-03-weekly-sync', '2026-11-10-product-review']` (old file). After the swap: `200 ['z']` (new file). No staging file was left behind. This proves request interleaving at the swap point, not kernel-level parallel reads. The design relies on POSIX `os.replace` atomicity (`index.py:115`) and a single read per request (`api.py:150`, `search.py:36`). |
| 13-02 503 states, app starts without index, index read per request | ✓ VERIFIED | Same as check 6. |
| 13-02 bad q, no match, k limits, bad k, search limit, edge boundary/encoding/empty/size/ordering | ✓ VERIFIED | Same as checks 2-4, plus `test_limit_returns_up_to_limit_results` and `test_default_results_are_a_prefix_of_a_larger_limit`. |

### Prohibitions

| Prohibition | Enforcement | Status |
| ----------- | ----------- | ------ |
| 13-01 No network, API key or embeddings | Import list `api.py:6-14`, grep with no hit, in-process TestClient | ✓ (deterministic verifier check) |
| 13-01 No hand-edit of uv.lock or dependency lines | CI `uv sync --locked` (`.github/workflows/ci.yml:24`). `uv lock --check` passes. | ✓ |
| 13-01 No ASGI server package or serve subcommand | `test_entry_point_declared` asserts the exact deps and `scripts == {"mnv": "mnv.cli:main"}` | ✓ |
| 13-01 No weakened or deleted test | `git diff` removes exactly 1 + 4 lines, each replaced by an exact assertion | ✓ (deterministic verifier check) |
| 13-01 / 13-02 No edit under openspec/ | `git diff b6aa73b HEAD -- openspec` is empty. `openspec validate` passes. | ✓ (deterministic verifier check) |
| 13-01 No field beyond the six | `test_fields_of_each_result` uses exact equality | ✓ |
| 13-01 No meeting-id fallback written into the index | `test_index_folder_saves_transcript_titles` | ✓ |
| 13-02 Error bodies are only the constants BAD_QUERY, BAD_K and INDEX_UNAVAILABLE | Every `HTTPException` in `api.py` uses a constant. Every 400/503 test asserts the exact body. | ✓ |
| 13-02 Never 422 for q or k | `test_bad_q_returns_400`, `test_k_rejects_bad_values_with_400` | ✓ |
| 13-02 No clamping of k | `test_k_rejects_bad_values_with_400[above_max,zero,negative]` | ✓ |
| 13-02 CLI unchanged, MAX_RESULTS stays 5 | Empty diff. `test_default_results_are_a_prefix_of_a_larger_limit`. | ✓ |
| 13-02 No index read at import or in create_app | `test_app_starts_without_index_and_reports_unavailable`, `test_lazy_index_built_after_start_is_served` | ✓ |
| 13-02 No pyproject or uv.lock change in plan 13-02 | `git diff 26fe71d HEAD -- pyproject.toml uv.lock` is empty | ✓ (deterministic verifier check) |
| 13-02 MUST NOT turn every exception into 503 | **No wired test.** The code catch list (`api.py:154`) differs from the plan and from `13-02-SUMMARY.md:25`. Observed directly: RuntimeError, AttributeError, ZeroDivisionError and IndexError inside `search()` each give 500. | ⚠️ unverified-prohibition, human review recommended |

## Required Artifacts

| Artifact | Status | Details |
| -------- | ------ | ------- |
| `src/mnv/api.py` | ✓ VERIFIED | 158 lines. Exports `create_app`, `parse_k`, `result_fields` and the constants. Imported by `tests/test_api.py`. |
| `src/mnv/index.py` | ✓ VERIFIED | Format 2 with a title per meeting row. Wired from `index_folder` to `build_index`. |
| `src/mnv/search.py` | ✓ VERIFIED | `search(index, query, limit=MAX_RESULTS)`. Called with a limit by the API and without one by the CLI. |
| `tests/test_api.py` | ✓ VERIFIED | 58 tests, all passing. |
| `tests/test_index.py`, `tests/test_search.py`, `tests/test_console_script.py` | ✓ VERIFIED | Updated with exact assertions and new limit and title tests. |
| `pyproject.toml`, `uv.lock` | ✓ VERIFIED | fastapi runtime dep, httpx2 dev dep, lock consistent. |

## Key Link Verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `api.py` | `search.py` | `load_index(index_dir)` then `search(index, q, limit)` and `format_time` (`api.py:150-153`) | WIRED |
| `api.py` | `index.py` | `DEFAULT_INDEX_DIR`, `FORMAT_VERSION`, `K1`/`B`/`TOKENIZER` checks (`api.py:13,62-67`) | WIRED |
| `index.py` | `ingest.py` | `titles[path.name] = transcript.title`, then `build_index(collected, titles)` (`index.py:169-170`) | WIRED |
| `tests/test_api.py` | `data/` | `index_folder(DATA_DIR, tmp_path / "index")` fixture | WIRED |

## Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
| -------- | ---- | ------ | --------- | ------ |
| `/api/search` response | results list | `index.json`, read per request, then BM25 `search()` | Yes. The verifier built the index from `data/` and got ranked sample meetings. | ✓ FLOWING |
| `title` field | meeting title | `meetings[].title` written from `Transcript.title` | Yes (`Weekly sync — 2026-11-03`; meeting-id fallback for .vtt) | ✓ FLOWING |

## Behavioral Spot-Checks

The `scratchpad/*.py` probes are ad-hoc verifier scripts kept outside the repo. They are not committed.

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Endpoint end to end on a fresh sample index | `uv run python scratchpad/probe_api.py` (TestClient) | 503 before the index exists, then 200 for the scenario, 400 for the bad q and k cases, `[]` for no match, title fallback, 503 for damaged and missing files | ✓ PASS |
| Damaged-index robustness | `uv run python scratchpad/fuzz_index.py` | `status counts {503: 31537, 200: 997}`, no other status | ✓ PASS |
| Request during index save | `uv run python scratchpad/probe_edges.py` | Old results before the swap, new results after it, no staging leftovers | ✓ PASS |
| Unexpected errors stay visible | same probe | RuntimeError, AttributeError, ZeroDivisionError and IndexError each give 500 | ✓ PASS (observed, not wired as a test) |

## Probe Execution

No `scripts/*/tests/probe-*.sh` exists and none is declared by the plans. Step 7c is not applicable.

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| API-001 | 13-01, 13-02 | Search endpoint (`openspec/changes/add-web-ui/specs/api/spec.md`) | ✓ SATISFIED | Checks 1-7. The spec scenario passes. |
| API-002 | none | Meeting endpoint | Out of scope (another ticket). Not mapped to Phase 13 in ROADMAP. Not orphaned. | — |

## Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| none | — | No TBD, FIXME, XXX, TODO or HACK in the phase files (`search.py:104` `placeholder="..."` is a `textwrap.shorten` argument) | — | — |
| `13-02-SUMMARY.md` | 25 | Stale claim: it lists AttributeError, ZeroDivisionError and IndexError as mapped to 503, but the code no longer catches them | ℹ️ Info | The documentation drifted after review fix 3cb315f |
| `13-01-PLAN.md` | 133, 367 | The research asked a human to check the packages (fastapi, httpx2 were flagged too-new). The unattended run replaced this with an automated check (PyPI source in uv.lock, `uv sync --locked`). | ℹ️ Info | Supply-chain review was not done by a person. The lock is consistent and comes from pypi.org. |
| `src/mnv/api.py` | 140 | No module-level ASGI `app` and no serve command. A server needs `create_app()` through a factory. | ℹ️ Info | Matches the plan ("no ASGI server package or serve subcommand"). "App starts" is proven through `create_app` and TestClient. |

## Human Verification Required

### 1. Exception-to-503 mapping (13-02 prohibition)

**Test:** Compare `src/mnv/api.py:154` with the 13-02 prohibition list and `13-02-SUMMARY.md:25`.
**Expected:** Accept the current caught set (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError). Or ask for a test that an unexpected exception gives 500, not 503.
**Why human:** This is a test-tier prohibition with no wired test, so it fails closed. The verifier observed the intended behaviour (unexpected errors give 500, and damaged indexes never give 500 across 32,534 fuzzed requests). Still, no regression test pins it, and the code diverges from the plan wording.

## Gaps Summary

There are no gaps. All 8 ticket acceptance checks are verified with code references, named passing tests and verifier-run commands. The test suite (220 passed), ruff and strict openspec validation are clean. The only open item is a flagged test-tier prohibition: the exception-to-503 catch list differs from the plan and has no regression test. Its intent was observed to hold. A person should accept it or ask for a test. This item does not block API-001.

---

_Verified: 2026-12-06T03:23:43Z_
_Verifier: Claude (gsd-verifier)_
