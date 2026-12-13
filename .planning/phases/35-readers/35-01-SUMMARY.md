---
phase: 35-readers
plan: "01"
status: complete
subsystem: search, api, web
tags: [ing-002, null-display, bm25, fastapi, html]

requires:
  - phase: 10
    provides: "BM25 search, Hit, format_time, cited speaker = speakers[0]"
  - phase: 13
    provides: "index validation (_index_titles) and the fixed 503 INDEX_UNAVAILABLE rule"
  - phase: 15
    provides: "meeting_href and the first-utterance-of-each-second anchor rule"
provides:
  - "mnv.search.UNKNOWN_SPEAKER, NO_TIME, display_speaker(), format_time(None)"
  - "Hit.speaker and Hit.start_seconds may be None; Chunk/UtteranceLike accept None"
  - "/api/search and /api/meetings/<id> serve null speaker/start as Unknown, null, --:--:--"
  - "index validation accepts None only for a chunk start, speakers-list elements, an utterance speaker and an utterance start"
  - "search page links an untimed hit without #t-; meeting page gives untimed items no id and no data-seconds"
affects: [35-02, 35-04, 35-05, 35-06, 35-07, 35-08]

actuals:
  tokens: 6189
  tasks: 3
  commits: 6
plan_head_before: af0f9bc7476a004276304bde41b141dadb859a47
plan_head_after: 680777a1e56c6690a386bc43d2eee39253fcf01b

tech-stack:
  added: []
  patterns:
    - "Null stays null in data; only display code maps it (display_speaker, format_time)"

key-files:
  created:
    - tests/test_null_display.py
  modified:
    - src/mnv/search.py
    - src/mnv/chunking.py
    - src/mnv/api.py
    - src/mnv/web.py
    - tests/test_api.py
    - tests/test_api_meeting.py
    - tests/test_web.py
    - tests/test_web_meeting.py

key-decisions:
  - "35-D01 applied: a null speaker or time stays null in data; display shows Unknown and --:--:--; the API returns start_seconds null, never 0; untimed items get no anchor and untimed links no #t- fragment"
  - "An API-002 utterance start must be null or a non-negative int; a negative start now gives 503 (T-35-02)"
  - "ING-002 stays unticked in REQUIREMENTS.md: requirements.ready-ids blocks it (shared with plans 35-04 to 35-08, which have no SUMMARY yet); this plan covers only its display part"

patterns-established:
  - "Display mapping: call display_speaker() before strip_control_chars() so the control-character rule still applies"

requirements-completed: [ING-002]  # display part only; REQUIREMENTS.md tick held by the shared-ID gate

coverage:
  - id: D1
    description: "mnv search, /api/search and the search page show a speakerless, untimed hit as Unknown and --:--:--, with no #t- link"
    requirement: "ING-002"
    verification:
      - kind: integration
        ref: "tests/test_null_display.py"
        status: pass
  - id: D2
    description: "/api/meetings/<id> serves null speaker and start; malformed chunk and utterance values still give 503"
    requirement: "ING-002"
    verification:
      - kind: integration
        ref: "tests/test_api_meeting.py#test_null_speaker_and_time_are_shown_as_unknown_and_dashes"
        status: pass
      - kind: integration
        ref: "tests/test_api.py#test_chunk_with_wrong_speaker_or_start_type_returns_503"
        status: pass
  - id: D3
    description: "Meeting page renders untimed items without id or data-seconds; values stay escaped"
    requirement: "ING-002"
    verification:
      - kind: integration
        ref: "tests/test_web_meeting.py#test_untimed_utterances_have_no_anchor_and_show_unknown_and_dashes"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_untimed_hit_with_markup_speaker_is_escaped_and_links_without_fragment"
        status: pass

duration: 9min
completed: 2026-12-13
---

# Phase 35 Plan 01: Null speaker and time display Summary

**`mnv search`, the HTTP API and both web pages now accept a null speaker and a null start time, and show them as `Unknown` and `--:--:--`. The data keeps null, and no fake `0`, `00:00:00` or `#t-0` link appears.**

## Performance

- **Duration:** about 9 min
- **Started:** 2026-12-13T15:40:18Z
- **Completed:** 2026-12-13T15:49:30Z
- **Tasks:** 3
- **Files modified:** 9 (1 created)

## Accomplishments

- `mnv.search` has `UNKNOWN_SPEAKER = "Unknown"`, `NO_TIME = "--:--:--"`, `display_speaker()` and `format_time(None)`. `Hit` carries `None` through, and `format_hit` maps it before control characters are stripped.
- `/api/search` returns `"speaker": "Unknown"`, `"start_seconds": null` and `"time": "--:--:--"`. An index with null speakers or starts is served (200), not answered with 503.
- `/api/meetings/<id>` returns Unknown, null and `--:--:--` for each untimed, speakerless utterance. Other wrong values still give 503: a number speaker, an empty speakers list, and a string, negative or bool start.
- The search page links an untimed hit to `/meetings/<quoted id>` with no fragment. The meeting page gives an untimed item no `id` and no `data-seconds`. Timed items keep the first-utterance-of-each-second anchor rule.

## Task Commits

1. **Task 1 (tracer): null hit through CLI, API and page.** RED `fef632f`, GREEN `a563c82`. The tracer verify was re-run after GREEN: 6 passed.
2. **Task 2: meeting API and index validation.** RED `e97e2aa`, GREEN `23181ae`.
3. **Task 3: anchor-free untimed page items.** RED `211f6af`, GREEN `680777a`.

## TDD Gate Compliance

Each task has a `test(35-01)` commit followed by a `feat(35-01)` commit. The RED evidence was JUnit XML from `pytest --junitxml`, and `check tdd-red-evidence` returned `RED_EVIDENCE_OK` for all three:

- **Task 1:** the target was `test_api_search_keeps_null_start_and_shows_display_text`. It failed on `assert 503 == 200`, because the index validator rejected the null start and speaker. All 6 new tests failed.
- **Task 2:** the target was `test_null_speaker_and_time_are_shown_as_unknown_and_dashes`. It failed on `503 == 200`. The `negative-start` case also failed on `200 == 503`, which proved the missing non-negative check. The five chunk-damage 503 cases passed at RED. They are regression guards: the validator already rejected those values, and Task 1 kept that.
- **Task 3:** the target was `test_untimed_utterances_have_no_anchor_and_show_unknown_and_dashes`. It failed on `500 == 200` (with `raise_server_exceptions=False`), because `render_meeting` called `int(None)`. The search unit cases and the escaped untimed hit passed at RED. They are guards for Task 1 code.

## Verification (observed)

- `uv run --offline --frozen pytest -q`: **1121 passed, 4 deselected** in 117.8s. The baseline before the plan was 1099 passed, 4 deselected, so this plan adds 22 tests.
- `uv run --offline --frozen ruff check .`: **All checks passed!**
- `grep -c '^UNKNOWN_SPEAKER = "Unknown"' src/mnv/search.py` = 1, and `grep -c '^NO_TIME = "--:--:--"' src/mnv/search.py` = 1.
- `tests/test_search.py` was not edited, and it still passes.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Sequencing] The `_format_utterance` change moved from Task 1 to Task 2**
- **Found during:** Task 1
- **Issue:** Task 1's action asked for the `_format_utterance` change, but only Task 2's tests use it. Doing it in Task 1 would have made Task 2's RED tests pass before any Task 2 code existed.
- **Fix:** The change landed in Task 2's GREEN commit.
- **Files modified:** src/mnv/api.py
- **Commit:** 23181ae

**2. [Rule 2 - Validation] A negative utterance start is now rejected**
- **Found during:** Task 2
- **Issue:** The old `_format_utterance` checked only `type(start) is int`, so `-1` was served. T-35-02 (the validation-bypass threat) and Task 2's behaviour list require a 503.
- **Fix:** The start must now be `None` or a non-negative int.
- **Files modified:** src/mnv/api.py
- **Commit:** 23181ae

**3. [Rule 3 - Lint] Import lines were merged in two test files**
- **Found during:** Tasks 2 and 3
- **Issue:** Ruff's isort rule rejects a second `from mnv.index import ...` line. The acceptance check "only added lines" therefore cannot hold literally.
- **Fix:** The existing import lines were merged in `tests/test_api_meeting.py` and `tests/test_web_meeting.py`. These are the only removed lines. No test was deleted or loosened.
- **Commits:** 23181ae, 211f6af

### Not done by design

- ING-002 was not ticked in REQUIREMENTS.md. The shared-ID gate (`requirements.ready-ids`) returned it as blocked, because plans 35-04 to 35-08 also declare it and have no SUMMARY yet. This plan delivers only ING-002's display rule. The reader part (a null speaker for a cue with no voice tag) comes in plans 35-04 to 35-07.

## Notes for later plans

- **PRC-001:** `src/mnv/web.py` changed (search-result link and meeting-page items). Plan 35-08 must capture the screenshot for the PR description.
- `tests/test_web_meeting.py` already fails `ruff format --check` at line 378, in code this plan did not write. CI (`.github/workflows/ci.yml`) runs only `ruff check` and `pytest`, not the formatter, so it is out of scope here.
- `mcp_search.py` and `cli._run_semantic` still pass `hit.start_seconds` to `format_time`, which now handles `None`. The semantic-side null handling belongs to plan 35-06.

## Self-Check: PASSED

- FOUND: src/mnv/search.py, src/mnv/api.py, src/mnv/web.py, src/mnv/chunking.py, tests/test_null_display.py
- FOUND commits: fef632f, a563c82, e97e2aa, 23181ae, 211f6af, 680777a
