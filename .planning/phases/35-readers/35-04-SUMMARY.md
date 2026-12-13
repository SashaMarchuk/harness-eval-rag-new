---
phase: 35-readers
plan: "04"
status: complete
subsystem: ingest
tags: [src-005, src-006, src-007, src-008, src-009, ing-002, webvtt, srt, whisper, readers]

requires:
  - phase: 35-02
    provides: "parse_transcript_bytes, numbered physical lines, _speaker_name, the SRC-008 title helper and ParseReport"
provides:
  - "webvtt, srt and whisper readers inside mnv.ingest.parse_transcript_bytes"
  - "READERS = ('whisper', 'webvtt', 'srt', 'speaker-lines', 'paragraphs'), in SRC-005 order"
  - "private _read_captions (WebVTT and SRT dialects), _read_segments, _merge_cues, _decode_references"
  - "synthetic fixtures teams.vtt, numbered.srt and whisper.json with hand-written oracles"
affects: [35-05, 35-07]

actuals:
  tokens: 12835   # chars/4 over the realized diff (51,338 chars)
  tasks: 3
  commits: 6
plan_head_before: f6e612f73bfc677385c60a2d3917be3dbbbc0899
plan_head_after: ec1ea324d7121b1028d83fa9e5a68fc092fb0f69

tech-stack:
  added: []
  patterns:
    - "One caption block walk with two dialects (timing regex, tag whitelist, identifier rule)"
    - "Cue times in integer milliseconds; merge on ms, then floor the start and divide the end"

key-files:
  created:
    - tests/test_ingest_captions.py
    - tests/test_ingest_segments.py
    - tests/fixtures/formats/teams.vtt
    - tests/fixtures/formats/teams.expected.json
    - tests/fixtures/formats/numbered.srt
    - tests/fixtures/formats/numbered.expected.json
    - tests/fixtures/formats/whisper.json
    - tests/fixtures/formats/whisper.expected.json
  modified:
    - src/mnv/ingest.py
    - tests/test_ingest_speaker_lines.py

key-decisions:
  - "35-D03 implemented: cue times are integer ms; start_seconds = start_ms // 1000, end_seconds = end_ms / 1000; JSON seconds use round(value * 1000)"
  - "35-D06 implemented: a non-object segment, a non-string text or a non-string speaker raises ValueError naming the segment index; a bad start or end keeps the text with no time; empty text is skipped"
  - "35-D15 implemented: closed tag whitelists (WebVTT c, i, b, u, v, ruby, rt, lang and timestamp tags; SRT i, b, u, font); a broken --> line is dropped and its block's other lines stay as stray text; no range check"
  - "35-D18 implemented: only complete, semicolon-terminated references decode (html5 names, at most 7 decimal or 6 hex digits); zero, surrogates and code points above U+10FFFF stay literal"
  - "35-04: caption hour fields are bounded to 9 digits, so a timing line with thousands of hour digits is not a timing line and int() never meets Python's digit limit"
  - "35-04: the first stray block before any cue is one speakerless utterance and is not reported; every later stray line is appended and reported"
  - "35-04: in a # title block only the # line is header; its other lines are stray text"

patterns-established:
  - "Caption and JSON oracles list speakers, starts, ends and words, and are compared field by field with format_parse_report"

requirements-completed: [SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-002]  # readers only; REQUIREMENTS.md tick held by the shared-ID gate (plans 35-05 to 35-08 also declare these IDs)

coverage:
  - id: D1
    description: "teams.vtt (GUID cue ids, hour-less times, <v Name> cues, NOTE block, merge, Name: prefix, speakerless cue) matches its hand-written oracle"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_teams_fixture_matches_its_hand_written_oracle"
        status: pass
    human_judgment: false
  - id: D2
    description: "data/2026-11-17-incident-retro.vtt gives webvtt, 6 utterances, Priya at 4 to 12.5, no header and the meeting id as title"
    requirement: "ING-002"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_incident_retro_is_read_through_the_byte_entry_point"
        status: pass
    human_judgment: false
  - id: D3
    description: "Comment 11 cue ids 'Date: cue-one' and '#cue-one' give one utterance (Sam, 1, Hello, 2.0), an empty header and the meeting id; a genuine # title and stray text are kept"
    requirement: "SRC-008"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_webvtt_cue_identifier_is_never_header_title_text_or_speaker"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_genuine_title_and_stray_text_around_a_cue_are_kept"
        status: pass
    human_judgment: false
  - id: D4
    description: "Literal URL query text, comparisons and autolinks stay as typed; inline clocks are never a speaker, in WebVTT and SRT"
    requirement: "SRC-007"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_literal_url_query_text_is_kept"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_inline_clock_is_never_a_speaker_and_never_cuts_text"
        status: pass
    human_judgment: false
  - id: D5
    description: "numbered.srt matches its oracle; SRT is chosen by a cue number then an hh:mm:ss,mmm timing line"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_numbered_srt_fixture_matches_its_hand_written_oracle"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_srt_is_chosen_by_a_number_line_then_a_timing_line"
        status: pass
    human_judgment: false
  - id: D6
    description: "The under-2-second merge: 1.999 s merges and 2.000 s does not, in WebVTT, SRT and JSON; different or missing speakers never merge"
    requirement: "SRC-007"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_merge_boundary_is_strictly_under_two_seconds"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_segments.py#test_merge_boundary_is_strictly_under_two_seconds"
        status: pass
    human_judgment: false
  - id: D7
    description: "whisper.json matches its oracle, also when named notes.txt; OpenAI Whisper without speakers gives None; bad shapes, bad times, BOM, deep nesting and fall-through JSON are handled"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_ingest_segments.py#test_whisperx_fixture_matches_its_hand_written_oracle"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_segments.py#test_deeply_nested_json_neither_raises_nor_hangs"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_segments.py#test_readers_follow_the_src005_order"
        status: pass
    human_judgment: false
  - id: D8
    description: "100,000-character crafted payloads parse in under 1 s in both caption formats"
    requirement: "SRC-007"
    verification:
      - kind: unit
        ref: "tests/test_ingest_captions.py#test_long_crafted_payloads_parse_fast"
        status: pass
    human_judgment: false

duration: 13min
completed: 2026-12-14
---

# Phase 35 Plan 04: WebVTT, SRT and Whisper JSON readers Summary

**`parse_transcript_bytes` now reads WebVTT, SRT and Whisper/WhisperX JSON, in SRC-005 order, with speakers, start and end times, and the under-2-second merge. Cue identifiers never leak into text, header or title. URL query text and inline clocks stay as typed.**

## Performance

- **Duration:** about 13 minutes (2026-12-13T16:32Z to 16:45Z)
- **Tasks:** 3 of 3
- **Files:** 8 created, 2 modified

## Accomplishments

- One caption block walk serves both WebVTT and SRT. Each dialect supplies its timing regex, its tag whitelist and its identifier rule. In WebVTT, the line before a timing line is always the cue identifier. In SRT, only a digits-only line there is the cue number.
- The speaker comes from the first `<v Name>` tag (WebVTT only). Without one, a valid SRC-006 `Name:` prefix on the first payload line gives the speaker. Otherwise the speaker is `None`, never `Unknown`.
- Whisper JSON is tried only when the text starts with `{`. Parse errors and `RecursionError` fall through to the next reader. An explicit `format` other than `whisper` skips JSON entirely.
- The old `parse_vtt`, `read_vtt` and `read_transcript` code is unchanged. Plans 35-05 and 35-07 move those callers.

## Task Commits

1. **Task 1 (tracer): Teams WebVTT through `parse_transcript_bytes`.** RED `b144761`, GREEN `76525c0`. Tracer gate: auto mode is off and `human_verify_mode` is the default (`end-of-phase`). The verify is automated only, so I re-ran it (5 passed) and moved on with no checkpoint.
2. **Task 2: cue ids, references, clocks, merge boundaries and SRT.** RED `094b2d2`, GREEN `2163752`.
3. **Task 3: Whisper and WhisperX JSON segments.** RED `fbbdc32`, GREEN `ec1ea32`.

## TDD Gate Compliance

Each task has a `test(35-04)` commit before its `feat(35-04)` commit. The RED evidence is JUnit XML from `pytest --junitxml`. `check tdd-red-evidence` returned `RED_EVIDENCE_OK` for all three tasks.

- **Task 1:** the target was `test_teams_fixture_matches_its_hand_written_oracle`. It failed on `assert 'paragraphs' == 'webvtt'`: automatic choice had no WebVTT reader yet. The other four new tests failed for the same reason.
- **Task 2:** the target was `test_numbered_srt_fixture_matches_its_hand_written_oracle`. It failed on `assert 'paragraphs' == 'srt'`. 22 tests failed, all of them SRT cases. The 37 WebVTT cases passed when they arrived, because Task 1 had already built the shared caption rules. Those cases are the comment 11 ids, the title and stray text, the URL text, clocks, the prefix rule, references, NOTE/STYLE/REGION, the broken timing line, tags, merge, ordering, empty cues, UTF-16, the timing guards and the huge-hour line.
- **Task 3:** the target was `test_whisperx_fixture_matches_its_hand_written_oracle`. It failed on `assert 'paragraphs' == 'whisper'`, and 24 tests failed in total. Five passed when they arrived, because they pin fall-through behaviour that already held: three non-whisper JSON shapes, deep nesting, and an explicit `paragraphs` format.

## Ported regression cases (prior art, rewritten for this API)

Each case is from the earlier branch's `tests/test_ingest_formats.py`. Each was written again against `parse_transcript_bytes` and the `Utterance(speaker, start, text, end)` shape:

- cue identifier → `test_webvtt_cue_identifier_is_never_header_title_text_or_speaker` (comment 11, both ids)
- literal query parameters → `test_literal_url_query_text_is_kept` (WebVTT and SRT; `&copy=2` added)
- inline clock and clock with text → `test_inline_clock_is_never_a_speaker_and_never_cuts_text` (4 payloads × 2 formats)
- literal colon → the `at 10:30: done` payload and `test_reserved_word_prefix_stays_text`
- a prefix cannot take words from a previous line → `test_name_prefix_cannot_reach_a_later_payload_line`
- SRT comparisons and inline formatting → `test_unknown_angle_bracket_text_is_kept`, plus the numbered.srt fixture
- standalone URL → the `https://example.org/meeting` payload
- stray clock lines after a cue → `test_stray_lines_after_a_cue_are_appended_and_reported`

The prior title and date tests were not ported, as the plan says. The prior test that decoded a 4,500-digit padded reference was not ported either: 35-D18 bounds the digit counts, so such a reference stays literal.

## Verification (observed)

- `uv run --offline --frozen pytest -q tests/test_ingest_captions.py`: **59 passed** (after Task 2).
- `uv run --offline --frozen pytest -q tests/test_ingest_segments.py tests/test_ingest_captions.py tests/test_ingest_speaker_lines.py`: **200 passed**.
- Regression: the old reader tests (`test_ingest_vtt.py`, `test_ingest_txt.py`, `test_ingest_read_transcript.py`, `test_ingest_header.py`, `test_ingest_report.py`, `test_ingest_speaker_lines.py`) stay green.
- Full gate: `uv run --offline --frozen pytest -q` gave **1418 passed, 4 deselected** in 114.2 s. `uv run --offline --frozen ruff check .` gave **All checks passed!**

## Decisions Made

- **35-D03, 35-D06, 35-D15 and 35-D18** are implemented as the plan states. See key-decisions for the exact rules.
- **Stray text before the first cue.** The first stray block becomes one speakerless, untimed utterance, and none of its lines is reported. Every later stray line is appended to the previous utterance and reported. This holds even before the first cue. This follows SRC-007 ("appended to the previous utterance, or become an utterance without speaker when there is none") and matches the paragraphs reader's block rule (35-D19).
- **`#` title block.** It must come before any cue or stray text. Only its `#` line goes into `header`. Any further lines in that block are stray text, so no word is lost. Under the plan's WEBVTT header rule, a `#` line inside the `WEBVTT` header block itself (no blank line between them) is file-header syntax.
- **Stray-line cleaning.** Each stray line is cleaned by itself: tags stripped, references decoded, whitespace collapsed. A line that is empty after cleaning (for example `</v>`) adds nothing and is not reported.
- **Whisper text.** Only the ends are stripped; the text is not decoded (35-D18). The speaker's internal whitespace is collapsed, and an empty speaker gives `None`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] READERS pin in `tests/test_ingest_speaker_lines.py` moved three times**
- **Found during:** Tasks 1, 2 and 3
- **Issue:** `test_unknown_reader_name_is_refused` pinned `READERS == ("speaker-lines", "paragraphs")`. Each task grows the tuple, and that file is in Task 1's regression check.
- **Fix:** The pin now holds the plan's tuple after each task: webvtt, then srt, then whisper. The `match=` check on the error message is unchanged, so the test is no weaker. The file is not in `files_modified`.
- **Commits:** 76525c0, 2163752, ec1ea32

**2. [Rule 2 - Correctness] Bounded caption hour digits and safe JSON time conversion**
- **Found during:** Tasks 1 and 3
- **Issue:** "Two or more digits" for hours, with no upper bound, lets `int()` meet Python's 4,300-digit limit and raise `ValueError` on a crafted timing line. In JSON, `1e306 * 1000` is infinite and `round()` raises `OverflowError`, and `float(10**400)` raises too.
- **Fix:** Hours take 2 to 9 digits in WebVTT and 1 to 9 in SRT. A longer timing line is dropped as a broken `-->` line, and its payload stays as text. `_json_ms` converts through `float()`, then checks that the millisecond value is finite and not negative. Overflow gives a bad time, not an error.
- **Tests:** `test_timing_line_with_thousands_of_hour_digits_is_kept_as_text`, and the `overflow` and `huge_int` cases of `test_bad_times_keep_the_text_without_a_time`
- **Commits:** 76525c0, ec1ea32

**3. [Lint] Segment shape check moved to `_segment_problem`**
- **Found during:** Task 3 GREEN
- **Issue:** ruff TRY004 asks for `TypeError` after an `isinstance` check, but 35-D06 requires `ValueError`.
- **Fix:** A helper returns the problem text, and `_read_segments` raises one `ValueError` that names the index. The behaviour is the same and no `noqa` is needed.
- **Commit:** ec1ea32

---

**Total deviations:** 3 auto-fixed (1 blocking, 1 correctness, 1 lint).
**Impact on plan:** No scope change. Each fix keeps a planned rule or guards a planned threat (T-35-08).

## Known Limitations

- A WebVTT block that holds two timing lines with no blank line between them is read as one cue. The second timing line stays in the payload text. Real exporters put a blank line between cues. Nothing in the plan covers this; it is a candidate new ticket.
- A caption tag split across two payload lines is not removed when it falls in stray text, which is cleaned line by line. Its text stays visible, so no word is lost.

## Known Stubs

None.

## Threat Flags

None. T-35-08 (ReDoS) is mitigated and tested. T-35-09 (text altered by decoding) is mitigated by the closed whitelist and the complete-reference decoder, with tests. T-35-10 (deep JSON) is mitigated and tested. No package was added (T-35-SC).

## Not done by design

- No requirement was ticked in REQUIREMENTS.md. All six IDs are shared with plans 35-05 to 35-08, which have no SUMMARY yet, so the shared-ID gate holds them.
- `mnv index` and `mnv ingest` still use the old readers. Plans 35-05 and 35-07 move them.

## Next Phase Readiness

Ready for 35-05. `parse_transcript_bytes` reads all five text and JSON formats. Plan 35-07 adds `docx` at the front of `READERS`.

## Self-Check: PASSED
