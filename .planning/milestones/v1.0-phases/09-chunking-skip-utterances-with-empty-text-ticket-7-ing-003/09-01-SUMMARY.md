---
phase: 09-chunking-skip-utterances-with-empty-text-ticket-7-ing-003
plan: 01
subsystem: ingest
tags: [chunking, python, pytest, ING-003]

requires:
  - phase: 03-chunking-ticket-4-ing-003
    provides: chunk_utterances, Chunk, UtteranceLike
  - phase: 02
    provides: read_txt (.txt reader) used by the scenario test
provides:
  - chunk_utterances skips utterances whose text is empty or only whitespace
  - ING-003 weekly sync scenario test with the real .txt reader
affects: [index, search]

actuals:
  tokens: 652
  tasks: 3
  commits: 3

plan_head_before: deb7a31a09187fc4029b087a07740dd92e0e9264
plan_head_after: f6cda4eb885b76a45a067464c84f17d4b1698394

tech-stack:
  added: []
  patterns:
    - "Blank-text skip is the first statement of the chunk loop, via str.strip()"
    - "Synthetic U utterances (Ghost speaker, distinct start time) prove the skip; the real reader proves the scenario"

key-files:
  created: []
  modified:
    - src/mnv/chunking.py
    - tests/test_chunking.py

key-decisions:
  - "Blank check is str.strip(), the same whitespace definition as the str.split() word count"
  - "Skipped utterances are dropped silently: no log, no exception, no new import"
  - "Scenario test also asserts chunk starts [5, 181] so a one-chunk-per-utterance chunker would fail"

requirements-completed: [ING-003]

coverage:
  - id: D1
    description: "chunk_utterances skips utterances with empty or whitespace-only text; no chunk, speaker, start time or text leaks from them"
    requirement: "ING-003"
    verification:
      - kind: unit
        ref: "tests/test_chunking.py -k blank (13 cases)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Weekly sync transcript chunked with the real .txt reader: meeting id, speaker, int start time, starts [5, 181]"
    requirement: "ING-003"
    verification:
      - kind: unit
        ref: "tests/test_chunking.py#test_weekly_sync_is_chunked"
        status: pass
    human_judgment: false
  - id: D3
    description: "No other ING-003 behaviour changed; the 17 existing chunking tests are untouched and pass"
    requirement: "ING-003"
    verification:
      - kind: other
        ref: "uv run pytest (56 passed); uv run ruff check . (All checks passed!); zero removed lines in tests/test_chunking.py since 39d4031"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-06
status: complete
---

# Phase 9 Plan 01: Chunking skips blank utterances Summary

**`chunk_utterances` now skips empty and whitespace-only utterances with one `str.strip()` guard, proved by 13 synthetic tests and a scenario test on the real weekly sync file.**

## Performance

- **Duration:** about 3 min
- **Started:** 2026-12-05T22:11:00Z (approx.)
- **Completed:** 2026-12-05T22:15:00Z (approx.)
- **Tasks:** 3
- **Files modified:** 2

## Accomplishments

- A blank utterance no longer makes an empty chunk, a ghost speaker, a wrong start time or stray spaces. It does not move the 120-word boundary.
- Non-blank text (`ok`, `?`, `  ok  `) is chunked byte for byte as before.
- The weekly sync sample, read with the real `read_txt`, gives two chunks starting at 5 and 181 seconds.

## AC to test map

| Check | Tests |
|-------|-------|
| AC1: blank utterance yields no chunk and leaks nothing | `test_blank_utterance_first_is_skipped`, `test_blank_utterance_in_the_middle_adds_nothing[empty/space/spaces/tab_newline/unicode_spaces]`, `test_blank_utterance_last_adds_nothing`, `test_all_blank_utterances_give_no_chunks`, `test_blank_utterance_does_not_shift_120_word_boundary[exactly_120/121]` |
| AC2: weekly sync chunked with the real reader | `test_weekly_sync_is_chunked` (also asserts starts `[5, 181]`) |
| AC3: nothing else changes | 17 existing tests unchanged; `test_non_blank_utterance_is_chunked_unchanged[short/punctuation/padded]`; `uv run pytest` 56 passed; ruff clean |

## Evidence

Task 1 red run (before the skip line existed):

```
FAILED tests/test_chunking.py::test_blank_utterance_first_is_skipped
======================= 1 failed, 17 deselected in 0.02s =======================
```

The unfixed chunker returned `Chunk(speakers=['Ghost', 'A'], start_seconds=0, text=' hello')`.

Task 2 mutation check (the 39d4031 chunker shadowed through PYTHONPATH, no product file touched):

```
10 failed, 3 passed, 17 deselected in 0.04s
```

Final counts: `tests/test_chunking.py` 31 passed (17 existing + 14 new); full suite:

```
============================== 56 passed in 0.03s ==============================
All checks passed!
```

Only `src/mnv/chunking.py` and `tests/test_chunking.py` differ from 39d4031 outside `.planning/`. `openspec/`, `pyproject.toml`, `uv.lock`, `src/mnv/ingest.py`, `src/mnv/__init__.py` and `data/` are unchanged. `src/mnv/chunking.py` still has exactly 3 import lines.

## Task Commits

1. **Task 1: Tracer, blank first utterance** - `3b1da52` (feat; red test and skip line in one commit, as the plan specifies)
2. **Task 2: Expand AC1 tests** - `ae66e5b` (test)
3. **Task 3: Weekly sync scenario and phase gate** - `f6cda4e` (test)

**Plan metadata:** committed after this file (docs: complete plan).

## Files Created/Modified

- `src/mnv/chunking.py` - skip guard as first statement of the loop, plus one docstring paragraph
- `tests/test_chunking.py` - 14 new test cases, `read_txt` import, `DATA_DIR` constant

## Decisions Made

None beyond the plan. The concurrency edge (backstop truth) holds by inspection: `chunk_utterances` has no module-level mutable state, no I/O and does not mutate its input.

## Deviations from Plan

None - plan executed exactly as written.

One tooling note, not a plan deviation: my first write of the `unicode_spaces` test case contained the literal characters instead of the escape sequences. I replaced them with ` 　` escapes before the Task 2 commit, so `tests/test_chunking.py` is pure ASCII as the plan requires.

## Known Stubs

None.

## Threat Flags

None. No new network, auth, file-access or schema surface. T-9-01 to T-9-03 mitigations hold (linear `str.strip()`, non-blank text unchanged, no output or log for skipped utterances).

## Issues Encountered

None.

## Next Phase Readiness

Phase 9 has one plan, so it is complete and ready for verification. Zero-width space (U+200B) text is still treated as non-blank (research A2, accepted, not pinned in a test).

## Self-Check: PASSED

- `src/mnv/chunking.py` and `tests/test_chunking.py` exist.
- Commits `3b1da52`, `ae66e5b`, `f6cda4e` are ancestors of HEAD.
