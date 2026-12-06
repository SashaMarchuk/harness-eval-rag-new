---
phase: 13-search-api-ticket-20-api-001
verified: 2026-12-06T03:47:37Z
status: passed
score: 28/28 must-haves verified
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
overrides_applied: 1
overrides:
  - must_have: "MUST NOT turn every exception into 503: only SearchError and the listed structural errors (KeyError, TypeError, AttributeError, ValueError, ZeroDivisionError, IndexError) become 503, so an unexpected bug stays visible"
    reason: "The rule holds on the verifier's own observation: RuntimeError, AttributeError, ZeroDivisionError and IndexError raised inside search() give 500 (re-observed 2026-12-06T03:47Z). No extra test is needed. The caught set at src/mnv/api.py:154 (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError) differs from the plan list, which is fine: it covers the damaged-index cases, and the fuzz gave only 200 or 503. Source: ticket 20, comment 13 (orch/20/ticket.txt:132-133 in the harness run folder)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06T03:47:37Z"
re_verification:
  previous_status: human_needed
  previous_score: 27/27
  gaps_closed:
    - "Human item: the 13-02 prohibition 'MUST NOT turn every exception into 503' is accepted by override (ticket comment 13, SashaMarchuk). It was not part of the earlier 27/27 count; it is now counted, so the score is 28/28."
  gaps_remaining: []
  regressions: []
---

# Phase 13: Search API (ticket 20, API-001) Verification Report

**Phase Goal:** Clients can search the saved index over HTTP and get cited results as JSON. Requirement: API-001 (`openspec/changes/add-web-ui/specs/api/spec.md`).
**Verified:** 2026-12-06T03:47:37Z
**Status:** passed
**Re-verification:** Yes. The earlier report (2026-12-06T03:23:43Z) was `human_needed` with one open item. A person resolved it in ticket comment 13.

## What changed since the earlier report

- `git diff e629290 HEAD --stat` shows only `13-VERIFICATION.md` (commit 51607aa). No source, test or lock file changed.
- `verification.fingerprint` gives the same digest as before: `v4:sha256:30e5d530...c677`.
- Because the code is unchanged, two probes are **carried forward** from the earlier report and were not re-run: the 32,534-request damaged-index fuzz and the index-swap concurrency probe. Everything in the "Commands run" table below was run in this session.
- Score: the two PLAN frontmatters hold 13 + 14 = 27 truths, which is the earlier 27/27. The earlier count left out the flagged prohibition. It now passes by override, so the score is 28/28.
- `accepted_at` in the override is the time this verifier recorded it. Comment 13 has no timestamp in `ticket.txt`.

## Sources read

- `openspec/changes/add-web-ui/specs/api/spec.md` (API-001 and API-002), `proposal.md` and `tasks.md`.
- `design.md` does **not exist** in `openspec/changes/add-web-ui/` (the folder has only `proposal.md`, `tasks.md` and `specs/`).
- `13-01-PLAN.md`, `13-02-PLAN.md`, both SUMMARYs, `13-REVIEW.md`, `13-REVIEW-FIX.md`.
- Ticket 20 (`orch/20/ticket.txt` in the harness run folder): comment 13 (the acceptance) and comment 16 (the working brief with the acceptance checks).

## Commands run by the verifier (this session)

| Command | Result |
| ------- | ------ |
| `uv run pytest` | `220 passed in 1.49s` |
| `uv run pytest tests/test_api.py -q` | `58 passed in 0.85s` |
| `uv run ruff check .` | `All checks passed!`, exit 0 |
| `openspec validate add-web-ui --type change --strict --no-interactive` | `Change 'add-web-ui' is valid`, exit 0 |
| `openspec validate --all --no-interactive` | `Totals: 5 passed, 0 failed (5 items)`, exit 0 |
| `openspec validate --all --strict --no-interactive` | `Totals: 1 passed, 4 failed`, exit 1. `change/add-web-ui` passes. `spec/ci`, `spec/index`, `spec/ingest` and `spec/search` fail, each with the same single finding: `[WARNING] overview: Purpose section is still a placeholder`. Strict mode turns warnings into failures. See Anti-Patterns: this predates the phase. |
| `git diff $(git merge-base HEAD main) HEAD -- openspec` and `git diff main HEAD -- openspec` | Both empty. The phase did not touch `openspec/`. |
| `gsd query verify.artifacts` 13-01 / 13-02 | 7/7 and 4/4 passed, exit 0 |
| `gsd query verify.key-links` 13-01 / 13-02 | 5/5 and 4/4 verified |
| `grep -nE 'TBD\|FIXME\|XXX\|TODO\|HACK'` on all 8 files changed since base `b6aa73b` (pyproject.toml, src/mnv/api.py, index.py, search.py, tests/test_api.py, test_console_script.py, test_index.py, test_search.py) | No hit, exit 1 |
| `uv run pytest --collect-only -q` plus grep for every test name cited below | Every cited name exists. Parameter counts: `test_k_rejects_bad_values_with_400` 11, `test_k_limits_results` 4, `test_bad_q_returns_400` 4, `test_no_match_returns_empty_list` 2, `test_unavailable_index_returns_503` 24. |
| `git diff --stat b6aa73b HEAD -- src/mnv/cli.py openspec` | Empty. No CLI change and no openspec edit. |
| `git diff --stat 26fe71d HEAD -- pyproject.toml uv.lock` | Empty. Plan 13-02 did not touch dependencies. |
| `git diff b6aa73b HEAD -- tests` removed lines | Exactly 5: `dependencies == []`, two meeting rows without `title`, and two `version == 1`. Each is replaced by an exact assertion of the new value. Nothing is weakened. |
| `uv lock --check` | `Resolved 24 packages`, exit 0 |
| `grep -nE 'human-check\|checkpoint:human\|human-verify'` on both PLAN files | No hit. No deferred human checks to harvest. |
| `uv run python scratchpad/reverify_probe.py` | 24/26 PASS. The 2 FAIL lines were a probe mistake: the query `the` matches only 4 chunks in the 3-file sample, so it cannot show the default of 5 or a count of 20. The k cap was re-checked with `k_probe.py` (next row). |
| `uv run python scratchpad/k_probe.py` (30 transcripts ingested through `index_folder`) | no k: `200 count=5`; k=1: `count=1`; k=7: `count=7`; k=20: `count=20`; every title non-empty |
| `ls index` at the repo root after the runs | `No such file or directory`. Nothing left behind. |

The `scratchpad/*.py` probes are ad-hoc verifier scripts outside the repo. They are not committed.

## Goal Achievement: ticket 20 acceptance checks

| # | Check | Status | Evidence |
| - | ----- | ------ | -------- |
| 1 | GET /api/search?q=&k= returns 200 with JSON results. Each result has meeting, speaker, time and snippet, plus what API-001 requires (meeting id, meeting title, start seconds). | ✓ VERIFIED | `src/mnv/api.py:36-45` builds exactly `meeting_id`, `title`, `speaker`, `start_seconds`, `time`, `snippet`. `api.py:144-153` loads the index per request and returns the list. Tests: `test_scenario_charged_twice_finds_weekly_sync_first`, `test_fields_of_each_result` (exact equality). Probe this session: `q=charged twice` gave 200, first result `{'meeting_id': '2026-11-03-weekly-sync', 'title': 'Weekly sync — 2026-11-03', 'speaker': 'Anna', 'start_seconds': 5, 'time': '00:00:05', 'snippet': ...}`; the key set of every item is exactly those six; `k=3` gave 200 and a list. |
| 2 | A meeting with no title returns the meeting id as title, never null or empty. | ✓ VERIFIED | `api.py:40` `"title": title or hit.meeting_id` (covers `None` and `""`). Tests: `test_title_uses_meeting_id_for_vtt`, `test_title_uses_meeting_id_without_heading[empty_heading,no_heading]`. Probe: `q=database connections outage` gave titles `['2026-11-17-incident-retro']` for the .vtt meeting. A broad query gave no null or empty title. `k_probe.py`: 30 heading-less .txt files, every title non-empty. |
| 3 | k defaults to 5, allowed 1..20. k=0, -1, 21 or a non-integer gives 400 with a short message (not 422, no clamping). k=1 and k=20 accepted; k caps the count. | ✓ VERIFIED | `api.py:17-33`: `parse_k` returns 5 for a missing k, else requires 1-9 ASCII digits in 1..20, else `HTTPException(400, BAD_K)`. k is typed `str`, so FastAPI never answers 422. Tests: `test_k_default_is_5`, `test_k_limits_results[one,seven,twenty,leading_zero]`, `test_k_rejects_bad_values_with_400` (zero, negative, above_max, word, empty, underscore, decimal, leading_space, plus_sign, arabic_indic_digit, huge). Probe: k=`0`,`-1`,`21`,`abc`,`2.5`,`''` all gave `400 {"detail":"k must be a whole number from 1 to 20"}`. `k_probe.py`: default 5, k=1 gives 1, k=20 gives 20 out of 30 matches. |
| 4 | Missing, empty or blank q gives 400 with a short message. | ✓ VERIFIED | `api.py:146-147`. Tests: `test_bad_q_returns_400[missing,empty,spaces,tabs_newlines]`, `test_bad_q_wins_over_missing_index`, `test_bad_q_is_checked_before_k`. Probe: missing, `""` and `"   "` all gave `400 {"detail":"q is required and must not be empty"}`. |
| 5 | A valid query with no matches gives 200 with an empty list. | ✓ VERIFIED | Tests: `test_no_match_returns_empty_list[unknown_word,punctuation_only]`. Probe: `q=zebra` gave `200 []`. |
| 6 | Missing or damaged index: the app still starts; /api/search gives 503 with a short message naming `mnv index`; no transcript text in the error. | ✓ VERIFIED | `create_app` reads no disk (`api.py:140-158`). `api.py:154-156` maps index failures to `HTTPException(503, INDEX_UNAVAILABLE)` `from None`. `_index_titles` (`api.py:60-137`) checks the index before ranking. Tests: `test_app_starts_without_index_and_reports_unavailable`, `test_lazy_index_built_after_start_is_served`, `test_unavailable_old_format_index_returns_503`, `test_unavailable_index_returns_503` (24 damage states, each asserts no `Errno`, `SECRET` or temp path), `test_invalid_postings_are_detected_also_for_queries_with_no_matches`. Probe this session: no index folder gave 503 with `...build it with: mnv index <folder>`; a damaged field holding `SECRET` plus 40 chars of real transcript text gave 503 with neither in the body; truncated JSON gave 503 with no temp path. Carried forward: fuzz of 32,534 damaged-index requests gave only 200 or 503. |
| 7 | Other unexpected exceptions are not mapped to 503; they stay 500. | ✓ PASSED (override) | Re-observed this session: RuntimeError, AttributeError, ZeroDivisionError and IndexError raised inside `search()` each gave `500 Internal Server Error`; after restoring `search`, the same request gave 200. **Scope limit:** the caught set at `api.py:154` is SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError. A KeyError, TypeError or ValueError caused by a code bug (not a damaged index) would still give 503. No test pins the 500 behaviour. SashaMarchuk accepted both points in ticket comment 13 ("No extra test needed ... Verify can pass"). See Overrides. |
| 8 | Behaviour matches API-001. | ✓ VERIFIED | API-001 asks for `GET /api/search?q=&k=`, a JSON list from the saved index with meeting id, meeting title, speaker, start seconds, `hh:mm:ss` time and snippet, and 400 for a missing or empty q. All are met (checks 1 and 4). The spec scenario (`q=charged twice` gives 200, first meeting `2026-11-03-weekly-sync`) passes in `test_scenario_charged_twice_finds_weekly_sync_first` and in this session's probe. `openspec validate add-web-ui --strict` is valid. API-002 is another ticket and is not in scope. |

**Score:** 8/8 ticket checks met (7 verified, 1 passed by override). Plan must-haves: 27/27 truths verified, plus 1 prohibition passed by override = 28/28. No truth is present without behaviour evidence.

## Plan must-haves (13-01, 13-02)

The code and tests are unchanged since the earlier report (same fingerprint). The earlier per-truth evidence still holds. Each truth was regression-checked this session by the full test run (220 passed) and the named tests above.

| Truth | Status | Evidence |
| ----- | ------ | -------- |
| 13-01 spec scenario, six fields, title fallback | ✓ VERIFIED | Checks 1, 2 and 8. |
| 13-01 title in saved index, format version 2 | ✓ VERIFIED | `index.py:20` `FORMAT_VERSION = 2`. Tests `test_meeting_rows_carry_given_titles` and `test_index_folder_saves_transcript_titles` pass. |
| 13-01 determinism (IDX-001) | ✓ VERIFIED | `tests/test_cli_index.py` passes in the full run. |
| 13-01 old index gives 503 | ✓ VERIFIED | `api.py:64-65`, `test_unavailable_old_format_index_returns_503`. |
| 13-01 dependencies, CLI unchanged | ✓ VERIFIED | `test_entry_point_declared` passes. `git diff --stat b6aa73b HEAD -- src/mnv/cli.py` is empty (re-run this session). |
| 13-01 edge concurrency (`verification: backstop`) | ✓ VERIFIED (directly observed, carried forward) | The index-swap probe in the earlier report. The code is unchanged. |
| 13-02 503 states, app starts without index, index read per request | ✓ VERIFIED | Check 6. |
| 13-02 bad q, no match, k limits, bad k, search limit, edge cases | ✓ VERIFIED | Checks 3-5, `test_limit_returns_up_to_limit_results`, `test_default_results_are_a_prefix_of_a_larger_limit`. |

### Prohibitions

| Prohibition | Enforcement | Status |
| ----------- | ----------- | ------ |
| No network, API key or embeddings | `api.py:6-14` imports only stdlib, fastapi and mnv. In-process TestClient. | ✓ |
| No edit under `openspec/` | `git diff` against merge-base and against `main` is empty | ✓ |
| No field beyond the six | `test_fields_of_each_result` uses exact equality. The probe found exactly six keys. | ✓ |
| Error bodies are only BAD_QUERY, BAD_K and INDEX_UNAVAILABLE | Every `HTTPException` in `api.py` uses a constant. The probe saw only those bodies. | ✓ |
| Never 422 for q or k; no clamping of k | Check 3 and check 4 | ✓ |
| No index read at import or in `create_app` | `test_app_starts_without_index_and_reports_unavailable` | ✓ |
| No weakened test; no pyproject or uv.lock change in 13-02; lock consistent | Re-checked this session: 5 removed test lines, each replaced by an exact assertion; empty diff from `26fe71d`; `uv lock --check` exit 0 | ✓ |
| No ASGI server package or serve command | `test_entry_point_declared` asserts the exact dependency list and scripts | ✓ |
| 13-02 MUST NOT turn every exception into 503 | No wired test. Re-observed: the four unexpected types give 500. | ✓ PASSED (override): SashaMarchuk, ticket comment 13 |

## Required Artifacts

| Artifact | Status | Details |
| -------- | ------ | ------- |
| `src/mnv/api.py` | ✓ VERIFIED | 158 lines. `create_app`, `parse_k`, `result_fields`, constants. Imported by `tests/test_api.py`. |
| `src/mnv/index.py`, `src/mnv/search.py` | ✓ VERIFIED | Format 2 with titles; `search(index, query, limit)`. |
| `tests/test_api.py` | ✓ VERIFIED | 58 tests, all passing. |
| `pyproject.toml`, `uv.lock` | ✓ VERIFIED | Unchanged since the earlier report. |

## Key Link Verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `api.py` | `search.py` | `load_index(index_dir)`, `search(index, q, limit)`, `format_time` (`api.py:150-153`) | WIRED |
| `api.py` | `index.py` | `DEFAULT_INDEX_DIR`, `FORMAT_VERSION`, `K1`/`B`/`TOKENIZER` (`api.py:13,62-67`) | WIRED |
| `index.py` | `ingest.py` | titles passed into `build_index` | WIRED |
| `tests/test_api.py` | `data/` | `index_folder(DATA_DIR, ...)` fixture | WIRED |

## Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
| -------- | ---- | ------ | --------- | ------ |
| `/api/search` response | results list | `index.json` read per request, then BM25 `search()` | Yes. The probe built the index from `data/` and got ranked sample meetings. | ✓ FLOWING |
| `title` field | meeting title | `meetings[].title` from `Transcript.title` | Yes (`Weekly sync — 2026-11-03`; meeting id fallback for the .vtt) | ✓ FLOWING |

## Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Endpoint end to end (checks 1-7) | `uv run python scratchpad/reverify_probe.py` | All check-related lines pass, except 2 lines whose query matched only 4 chunks (a probe mistake, see the next row) | ✓ PASS |
| k default and cap | `uv run python scratchpad/k_probe.py` | 5 / 1 / 7 / 20 results for no k / 1 / 7 / 20 | ✓ PASS |
| Unexpected errors stay 500 | `reverify_probe.py` | RuntimeError, AttributeError, ZeroDivisionError, IndexError each give 500 | ✓ PASS (observed; accepted by override with no test) |
| Damaged-index fuzz | earlier report `fuzz_index.py` | `{503: 31537, 200: 997}` | ✓ PASS (carried forward) |

## Probe Execution

No `scripts/*/tests/probe-*.sh` exists and the plans declare none. Step 7c is not applicable.

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| API-001 | 13-01, 13-02 | Search endpoint (`openspec/changes/add-web-ui/specs/api/spec.md`) | ✓ SATISFIED | Checks 1-8. The spec scenario passes. |
| API-002 | none | Meeting endpoint | Out of scope (another ticket; not mapped to Phase 13 in ROADMAP). Not orphaned. | — |

## Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| phase source files | — | No TBD, FIXME, XXX, TODO or HACK | — | — |
| `openspec/specs/*/spec.md` | — | `openspec validate --all --strict` fails 4 of 5 items because the `## Purpose` text is still a placeholder. The non-strict run passes 5/5, and the change itself is valid under `--strict`. | ℹ️ Info | Predates this phase: the branch has no diff under `openspec/`. CLAUDE.md forbids GSD from editing `openspec/`. A fix belongs in a separate ticket. |
| `13-02-SUMMARY.md` | 25 | Stale claim: it lists AttributeError, ZeroDivisionError and IndexError as mapped to 503. The code no longer catches them (since review fix 3cb315f). | ℹ️ Info | Documentation drift only. The override records the real caught set. |
| `13-01-PLAN.md` | 133, 367 | The research asked for a human package check. The unattended run replaced it with an automated check (exact names, PyPI source in uv.lock, `uv sync --locked`). This is a plan decision, not a `<human-check>` block. | ℹ️ Info | No person reviewed the supply chain. The lock is consistent and comes from pypi.org. |
| `src/mnv/api.py` | 140 | No module-level ASGI `app` and no serve command. A server needs `create_app()` as a factory. | ℹ️ Info | Matches the plan. "App starts" is proven through `create_app` and TestClient. |

## Human Verification Required

None. The only earlier item is resolved by the override from ticket comment 13.

## Gaps Summary

There are no gaps. All 8 ticket acceptance checks are met. Seven are verified with named passing tests and probe output from this session. Check 7 passes by override: the four unexpected exception types were re-observed to give 500, and SashaMarchuk accepted that no test is needed and that the caught set differs from the plan. Check 7 has one limit, stated openly: a KeyError, TypeError or ValueError caused by a code bug would give 503, not 500. `uv run pytest` (220 passed), `uv run ruff check .` and `openspec validate add-web-ui --strict` are clean. The only openspec failure is `--all --strict`, which comes from placeholder Purpose text in the main specs and predates this phase.

---

_Verified: 2026-12-06T03:47:37Z_
_Verifier: Claude (gsd-verifier)_
