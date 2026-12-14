---
phase: 38-store-format-2-windows-and-segments
plan: 03
subsystem: ingest
tags: [readers, source-line, webvtt, srt, docx, citations]

requires:
  - phase: 35-readers
    provides: "_numbered_lines, _read_speaker_lines, _read_paragraphs, _read_captions, _merge_cues"
provides:
  - "Utterance.source_line: int | None, excluded from equality (D-02, D-14)"
  - "_Cue.line carried through _read_captions and _merge_cues"
  - "tests/test_ingest_source_line.py: hand-written start lines for every reader"
affects: [38-05]

actuals:
  tokens: 3301
  tasks: 2
  commits: 7  # ledger range; includes 2 docs commits (SUMMARY, STATE) and the follow-up test commit
plan_head_before: 6baa9ec43c15dc84a874528c8efed2af062b5840
plan_head_after: 7c894a0ebf2fded2b5fb60a9ff044fcc8eba5fce

tech-stack:
  added: []
  patterns:
    - "A field that must not change reader equality uses field(default=None, compare=False)"
    - "An appended line rebuilds an utterance with dataclasses.replace, so every other field survives"
    - "Inline caption fixtures are built line by line with a _lines(*lines) helper and a line-number comment per line"

key-files:
  created:
    - tests/test_ingest_source_line.py
  modified:
    - src/mnv/ingest.py

key-decisions:
  - "38-03: a timed cue starts at its identifier line, else its timing line, never at the first line of its block; stray lines before the identifier in the same block do not move it"
  - "38-03: in one SRT block with several timing lines, a later cue starts at its number line only when the reader accepts that line as the next cue number; otherwise it starts at its timing line"
  - "38-03: a cue in the WEBVTT header block (no blank line after WEBVTT) starts at its timing line"

requirements-completed: [LAY-001, STO-001]

coverage:
  - id: D1
    description: "Speaker-line, paragraph and DOCX utterances carry their 1-based start line; appended lines do not move it"
    requirement: STO-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_text_readers_record_start_lines"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_paragraph_block_after_header_starts_at_its_first_line"
        status: pass
    human_judgment: false
  - id: D2
    description: "WebVTT and SRT utterances start at the cue identifier line, else the timing line; merged cues keep the first line; stray text starts at its first kept line"
    requirement: STO-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_caption_readers_record_cue_lines"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_inline_captions_keep_their_text"
        status: pass
    human_judgment: false
  - id: D3
    description: "Whisper JSON utterances have source_line None"
    requirement: STO-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_whisper_has_no_source_line"
        status: pass
    human_judgment: false
  - id: D4
    description: "source_line takes no part in Utterance equality; every existing reader test passes unchanged"
    requirement: LAY-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_source_line.py#test_source_line_is_not_part_of_equality"
        status: pass
      - kind: unit
        ref: "uv run pytest tests/test_ingest_formats.py tests/test_ingest_txt.py tests/test_ingest_vtt.py tests/test_ingest_captions.py tests/test_ingest_docx.py tests/test_ingest_segments.py tests/test_ingest_speaker_lines.py tests/test_ingest_header.py -q (393 passed)"
        status: pass
    human_judgment: false

duration: 4min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 03: Reader source lines Summary

**Every reader now sets `Utterance.source_line`, the 1-based line where an utterance starts in the decoded file. Speaker lines, paragraphs and DOCX use the first line of the utterance. WebVTT and SRT use the cue identifier line, else the timing line. Whisper JSON leaves it None. The field is excluded from equality, so no existing reader assertion changed.**

## Performance

- **Duration:** about 4 min
- **Started:** 2026-12-14T06:14:51Z
- **Completed:** 2026-12-14T06:19:01Z
- **Tasks:** 2
- **Files:** 2 (1 created, 1 modified)

## Accomplishments
- `Utterance.source_line: int | None = field(default=None, compare=False)` is the last field of `Utterance` (D-02, D-14).
- `_read_speaker_lines` passes the speaker line's number. An appended line now uses `dataclasses.replace`, so it keeps the line (Pitfall 4).
- `_read_paragraphs` remembers the first line number of each block. A `#` header line still counts as line 1.
- `_read_docx` needed no change of its own. It goes through the two readers above.
- `_Cue.line` is new:
  - A timed cue takes its identifier line, else its timing line.
  - Stray text before the first cue takes its first kept line. A dropped broken timing line does not count.
  - Stray text appended to a cue keeps that cue's line.
  - `_merge_cues` keeps `previous.line`, as it keeps `previous.start_ms`.
- `_read_segments` (Whisper, WhisperX) leaves `line` None.

## Hand-written line numbers pinned by the tests

| Source | Start lines |
|--------|-------------|
| `tests/fixtures/formats/turns.txt` | 4, 5, 6, 8, 9 |
| `tests/fixtures/formats/ukrainian.txt` | 1, 5, 9, 13, 17, 21, 26, 31 |
| `tests/fixtures/formats/document.docx` | 4, 8 |
| `data/2026-11-03-weekly-sync.txt` | 2 to 14 |
| `tests/fixtures/formats/numbered.srt` | 1, 5, 9, 13 |
| `tests/fixtures/formats/teams.vtt` | 3, 13, 17, 21, 25 |
| inline WebVTT | 4, 6, 10, 16 |
| inline WebVTT, cue in the header block | 2 |
| inline SRT, three cues in one block | 1, 4, 8 |
| inline SRT, stray line above the cue number | 1, 6 |
| `tests/fixtures/formats/whisper.json` | None, None, None |

In `document.docx`:
- A soft break in the Anna paragraph makes line 5.
- An empty paragraph makes line 6.
- Lines 5 and 7 are appended to Anna (the oracle's `appended_lines`), so Omar starts at line 8.

## Task Commits

1. **Task 1: Text readers record the starting line**
   - `efdfc86` (test, RED)
   - `8706382` (feat, GREEN)
2. **Task 2: Caption readers record the cue line; Whisper JSON has none**
   - `9509017` (test, RED)
   - `fe23277` (feat, GREEN)
   - `7c894a0` (test, added after review): pins that a cue never starts at its block's first line

**Plan metadata:** see the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 1:**
  - RED was `efdfc86`. The JUnit report verdict was `RED_EVIDENCE_OK` (`target_test_failed`, target `test_text_readers_record_start_lines[turns]`).
  - Semantic assessment: all 6 tests were collected and ran. Each failed in its body. Five raised `AttributeError: 'Utterance' object has no attribute 'source_line'`. One raised `TypeError` for the `source_line` keyword. That is exactly the missing D-02 field, not a collection or fixture fault.
  - The first classifier run returned `INVALID_RED` (`no_target_test_failure`), because the target was named without its parameter id. The record was resubmitted with the exact id, and the same report was accepted.
  - GREEN was `8706382`.
- **Task 2:**
  - RED was `9509017`. The JUnit report verdict was `RED_EVIDENCE_OK` (`target_test_failed`, target `test_caption_readers_record_cue_lines[inline-webvtt]`).
  - Semantic assessment: all 5 caption cases failed on the planned equality assertion. The speakers matched the expectation, and every `source_line` was None, because `_Cue` did not carry a line yet.
  - `test_whisper_has_no_source_line` and `test_inline_captions_keep_their_text` passed at RED by design. They pin behaviour that already held: Whisper has no lines, and the inline cue structure.
  - GREEN was `fe23277`.
- No REFACTOR commit was needed.

## Files Created/Modified
- `src/mnv/ingest.py`: `Utterance.source_line`, `_Cue.line`, and the line passed by the speaker-lines, paragraphs, caption and merge code.
- `tests/test_ingest_source_line.py`: 6 test functions, 14 test cases.

## Decisions Made
- A timed cue starts at its identifier or timing line, never at `block[0]`. Stray lines can come before the identifier in the same block. They are appended to the previous cue, or form a stray utterance before the first cue. The `srt-stray-before-number` case pins this. With the cue line changed to the block's first line, that case fails (mutation-checked, then restored).
- Several timing lines can share one SRT block. There, a later cue starts at its number line only when the reader accepts that line as the next cue number (the `end -= 1` branch). A rejected number line stays text of the previous cue, so the later cue starts at its timing line. The inline SRT case pins both branches.
- A cue in the `WEBVTT` header block starts at its timing line, not at line 1.
- The inline caption texts are built with a `_lines(*lines)` helper. A literal `"\n".join([...])` fails ruff FLY002.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Strength] More cases than the plan listed**
- **Found during:** Task 1 and Task 2
- **Issue:** the fixtures alone do not reach three branches: a paragraph block after a `#` header, a cue in the WEBVTT header block, and several cues in one SRT block. A wrong line in any of them would go unseen.
- **Fix:** the new tests cover these cases:
  - `test_paragraph_block_after_header_starts_at_its_first_line`
  - the `webvtt-header-cue`, `inline-srt` and `srt-stray-before-number` cases
  - `test_inline_captions_keep_their_text`, which pins the cue structure that the inline line numbers rely on
- **Files modified:** `tests/test_ingest_source_line.py`
- **Committed in:** `efdfc86`, `9509017`, `7c894a0`

---

**Total deviations:** 1 auto-fixed (tests only). **Impact on plan:** no scope added; production code is as planned.

The plan was written for a parallel worktree. It ran here after 38-01 and 38-02, so the store was already format 2. The plan touches only `src/mnv/ingest.py` and its new test file, so this changed nothing.

## Verification (plan-level)

- `uv run pytest tests/test_ingest_source_line.py -q`: `14 passed`.
- The eight existing reader test files: `393 passed`. None of them was edited.
- `uv run pytest -q` on the final code (`7c894a0`): `1741 passed, 4 deselected in 118.74s`. Before this plan the count was 1727, and the 14 new cases make 1741. The 4 deselected tests are the `-m model` tests.
- `uv run ruff check .`: `All checks passed!`
- `grep -c "compare=False" src/mnv/ingest.py`: `1`.

## Issues Encountered

None.

## Known Stubs

| File | Line | Stub | Resolved by |
|------|------|------|-------------|
| `src/mnv/layers.py` | `source_line=None` in `build_meeting_layers` | The store column `utterances.source_line` is still always NULL. The readers now carry the value; writing it is not part of this plan. | plan 38-05 Task 2 |

## Requirements Status

`requirements-completed` copies the plan's `[LAY-001, STO-001]`, as the template asks. `REQUIREMENTS.md` does not tick them yet. `requirements.ready-ids` blocked both, because sibling plans of phase 38 also declare them and have no SUMMARY yet. They are ticked when the last declaring plan finishes.

`roadmap.update-plan-progress 38 38-03 complete` made no change. `ROADMAP.md` already showed phase 38 as In Progress, and the tool counted 3 of 8 summaries.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Plan 38-05 Task 2 can write `utterance.source_line` into `utterances.source_line`. The value is already on every `Utterance` that the readers return.

## Self-Check: PASSED

- FOUND: `tests/test_ingest_source_line.py`, `src/mnv/ingest.py`
- FOUND commits: `efdfc86`, `8706382`, `9509017`, `fe23277`, `7c894a0`

---
*Phase: 38-store-format-2-windows-and-segments*
*Completed: 2026-12-14*
