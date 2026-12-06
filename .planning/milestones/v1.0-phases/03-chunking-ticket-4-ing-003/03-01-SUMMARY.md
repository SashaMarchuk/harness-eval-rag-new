---
phase: 03-chunking-ticket-4-ing-003
plan: 01
subsystem: ingest
tags: [chunking, python, stdlib, pytest]

requires: []
provides:
  - "src/mnv/chunking.py: Chunk, UtteranceLike, MAX_WORDS, chunk_utterances (ING-003)"
  - "tests/test_chunking.py: 17 tests for ticket #4 checks A1-A6"
affects: [index (IDX-001), readers (ING-001, ING-002)]

actuals:
  tokens: 1700
  tasks: 3
  commits: 2
plan_head_before: 95403fdae7f92e85e6eb6a9f9bce7a07c1f71d94
plan_head_after: c6692950e980c3294aa33e2cc7d7c01c56bb7f4d
commits: 2

tech-stack:
  added: []
  patterns:
    - "Structural typing.Protocol for the utterance shape, so the chunker imports no reader module"
    - "Single left-to-right pass; join text once per chunk"

key-files:
  created:
    - src/mnv/chunking.py
    - tests/test_chunking.py
  modified: []

key-decisions:
  - "chunk_utterances takes meeting_id as a plain string; the caller derives it with Path(file).stem. No path helper."
  - "Input is the UtteranceLike protocol (speaker, start_seconds, text); the chunker does not import mnv.ingest."
  - "Word count is len(text.split()); chunk text is the utterance texts joined by one space, with no speaker prefix."
  - "A7 weekly-sync test not added: the .txt reader is not on this branch."

requirements-completed: [ING-003]

coverage:
  - id: D1
    description: "Chunks of at most 120 words, utterances never split, oversize utterance alone"
    requirement: ING-003
    verification:
      - kind: unit
        ref: "tests/test_chunking.py#test_boundary_exactly_120_words_stays_one_chunk"
        status: pass
      - kind: unit
        ref: "tests/test_chunking.py#test_oversize_utterance_is_own_chunk"
        status: pass
      - kind: unit
        ref: "tests/test_chunking.py#test_never_split_each_utterance_text_whole_in_one_chunk"
        status: pass
    human_judgment: false
  - id: D2
    description: "Each chunk keeps meeting id, unique speakers in first-appearance order, start of first utterance, text"
    requirement: ING-003
    verification:
      - kind: unit
        ref: "tests/test_chunking.py#test_tracer_end_to_end_chunks_carry_all_fields"
        status: pass
      - kind: unit
        ref: "tests/test_chunking.py#test_speakers_computed_per_chunk"
        status: pass
      - kind: unit
        ref: "tests/test_chunking.py#test_start_seconds_is_first_utterance_start"
        status: pass
    human_judgment: false
  - id: D3
    description: "Scenario on the real weekly sync file (ING-003 scenario)"
    requirement: ING-003
    verification: []
    human_judgment: true
    rationale: "The .txt reader (ticket #2) is not on this branch, so no test runs the real sample file yet. A follow-up must add it."

duration: 3min
completed: 2026-12-05
status: complete
---

# Phase 3 Plan 1: Chunking (ING-003) Summary

**Stdlib-only `chunk_utterances` that groups utterances into chunks of at most 120 whitespace-split words, keeps utterances whole, and records meeting id, unique speakers, first start time and text.**

## Performance

- **Duration:** about 3 min
- **Started:** 2026-12-05T18:53:37Z
- **Completed:** 2026-12-05T18:56:31Z
- **Tasks:** 3
- **Files modified:** 2 (both new)

## Accomplishments

- `src/mnv/chunking.py`: `MAX_WORDS = 120`, the `UtteranceLike` protocol, the frozen `Chunk` dataclass (`meeting_id`, `speakers`, `start_seconds`, `text`) and `chunk_utterances`.
- `tests/test_chunking.py`: 17 tests, no skip markers, no new dependency.
- Gates: `uv run pytest` gives `18 passed` (1 package test + 17 chunking tests); `uv run ruff check .` gives `All checks passed!`.

## Ticket #4 check to test map

| Check | Test(s) |
|-------|---------|
| A1 | test_group_consecutive_utterances_while_at_most_120_words, test_boundary_exactly_120_words_stays_one_chunk, test_boundary_121_words_starts_new_chunk, test_boundary_word_count_splits_on_any_whitespace |
| A2 | test_never_split_each_utterance_text_whole_in_one_chunk, test_oversize_utterance_is_own_chunk[first/middle/last] |
| A3 | test_time_gap_does_not_break_chunk, test_speaker_turn_does_not_break_chunk |
| A4 | test_speakers_unique_in_order_of_first_appearance, test_speakers_computed_per_chunk |
| A5 | test_start_seconds_is_first_utterance_start, test_chunk_fields_are_exactly_the_four_ticket_fields (no end time) |
| A6 | test_chunk_fields_are_exactly_the_four_ticket_fields, test_meeting_id_is_kept_on_every_chunk, test_tracer_end_to_end_chunks_carry_all_fields |
| A7 | Not added. See below. |

## A7: weekly-sync test not added

`src/mnv/ingest.py` (the `.txt` reader, ING-001, ticket #2) is not in this checkout. Read-only check on main: `git cat-file -e main:src/mnv/ingest.py` failed, so main does not have it either (main is at `3663c7f`). The plan forbids merging or reading files from another branch, and CLAUDE.md forbids skipped tests, so no test was written. The synthetic tests cover the grouping rules. A follow-up should add `test_weekly_sync_is_chunked` once the reader is on the branch. Expected values from research: chunk starts `[5, 181]`, meeting id `2026-11-03-weekly-sync`.

## Task Commits

1. Task 1 (tracer): `3c861d2` feat(03-01): add utterance chunker with tracer tests (ING-003)
2. Task 2: `c669295` test(03-01): prove grouping and metadata rules for chunks (ING-003 A1-A5)
3. Task 3: no code commit (A7 absent, phase gate only)

## Deviations from Plan

None - plan executed exactly as written. Two small notes:

- Task 1's commit ends with the Opus 5.5 trailer only. Task 2's commit carries both the Sonnet 5.5 trailer from the system attribution reminder and the Opus 5.5 trailer required by the dispatch. History was not rewritten.
- The tracer gate ran in default mode (end-of-phase, automated-only verify): the verify was re-run and passed, so expansion continued with no checkpoint.

## Known Stubs

None.

## Threat Flags

None. The module only calls `str.split`, `str.join` and `dict.fromkeys`; it has no I/O, network or path handling (T-3-01 mitigated by the single pass and one join per chunk; T-3-02 accepted; T-3-SC: `pyproject.toml` and `uv.lock` unchanged).

## Issues Encountered

None.

## Next Phase Readiness

Ready for the BM25 index work (IDX-001). The reader tickets (#2, #3) must expose `speaker`, `start_seconds`, `text` on their utterances, or the `UtteranceLike` names change in `src/mnv/chunking.py` only.

## Self-Check: PASSED
