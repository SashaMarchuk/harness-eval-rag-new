---
phase: 35-readers
plan: "02"
status: complete
subsystem: ingest
tags: [src-005, src-006, src-007, src-008, src-009, ing-001, readers, parse-report]

requires:
  - phase: 02
    provides: "parse_txt / read_txt and the frozen Utterance and Transcript dataclasses"
  - phase: 35-01
    provides: "display code that accepts a null speaker and a null start (Unknown, --:--:--)"
provides:
  - "mnv.ingest.parse_transcript_bytes(raw, *, filename, format, meeting_id, drive_created_time)"
  - "mnv.ingest.ParseReport, EmptyTranscriptError(ValueError), READERS = ('speaker-lines', 'paragraphs')"
  - "mnv.ingest.meeting_id_from_name (SRC-004 id rule) and format_parse_report (35-D08 line)"
  - "Utterance.speaker / start_seconds may be None; Utterance.end_seconds; Transcript.header / date / report"
  - "speaker-lines and paragraphs readers; SRC-008 header, title and date rules with comment 78"
  - "synthetic fixtures tests/fixtures/formats/turns.txt and ukrainian.txt with hand-written oracles"
affects: [35-03, 35-04, 35-05, 35-06, 35-07]

actuals:
  tokens: 13953
  tasks: 3
  commits: 6
plan_head_before: 56f0cbd95c6006479959503c93c4e6dc8a165733
plan_head_after: bcab07ae2f11d201c46a331c7fc888d543ccb83d

tech-stack:
  added: []
  patterns:
    - "Byte-level entry point: decode (BOM / UTF-16 / strict UTF-8), split on CR/LF only, number physical lines from 1"
    - "Linear parsing: bounded counts, a 45-character colon search, a frozenset word scan instead of a date grammar"

key-files:
  created:
    - tests/test_ingest_speaker_lines.py
    - tests/test_ingest_header.py
    - tests/test_ingest_report.py
    - tests/fixtures/formats/turns.txt
    - tests/fixtures/formats/turns.expected.json
    - tests/fixtures/formats/ukrainian.txt
    - tests/fixtures/formats/ukrainian.expected.json
  modified:
    - src/mnv/ingest.py

key-decisions:
  - "35-D02: READERS = ('speaker-lines', 'paragraphs') for now, in SRC-005 order; an unknown format raises ValueError listing them"
  - "35-D03: start_seconds stays int (or None); end_seconds: float | None = None is the new last field, so Utterance('Al', 1, 'One.') still constructs"
  - "35-D05: a name word starts with a letter or digit and may then hold letters, digits, combining marks and . ' ’ - _; the name needs a letter (Speaker 1 yes, 12 no)"
  - "35-D08: format_parse_report gives 'reader=<id> utterances=<n> appended=<l1,l2|none> no_speaker=<a> no_time=<b> timed=<k>/<n>'; timed_share is exactly k / n"
  - "35-D10: the title fallback is meeting_id, else meeting_id_from_name(filename), else None; an aware Drive time is converted to UTC, a naive one is taken as UTC"
  - "35-D11 locked A1: the T and Z inside one ISO 8601 date-time token are separators, so 2026-11-10T14:00:00Z is a date line and never the title"
  - "35-D11 locked A2: 'and' is not in the comment 78 word set, so '1 hr and 30' may be the title"
  - "35-D12: the speaker-lines threshold counts all non-blank lines, header and # lines included; exactly half qualifies"
  - "35-D18: the text readers never decode character references (&amp; stays &amp;)"
  - "35-D19: paragraphs take only a # first non-blank line as header and title; each blank-line block is one speakerless, untimed utterance; nothing is appended"

patterns-established:
  - "Fixture oracles (*.expected.json) sit next to the fixture and are compared field by field; they are never computed with ingest code"

requirements-completed: [SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-001]  # text readers only; REQUIREMENTS.md tick held by the shared-ID gate (plans 35-03 to 35-07 also declare them)

coverage:
  - id: D1
    description: "turns.txt goes from bytes to a Transcript whose reader, counts, speakers, starts, title, date, header, appended lines and words match the hand-written oracle"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_turns_fixture_matches_its_hand_written_oracle"
        status: pass
  - id: D2
    description: "weekly-sync through parse_transcript_bytes gives Anna, 5 and the # title; a stray line is appended and reported"
    requirement: "ING-001"
    verification:
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_weekly_sync_is_read_through_the_byte_entry_point"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_stray_line_ends_the_previous_utterance_and_is_reported"
        status: pass
  - id: D3
    description: "SRC-006 label styles, reserved words in every case, valid and refused names, inline clocks"
    requirement: "SRC-006"
    verification:
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_reserved_word_is_refused_as_name_and_as_last_word"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_inline_clock_is_never_a_speaker_and_never_cuts_text"
        status: pass
  - id: D4
    description: "Seven encodings of weekly-sync and turns read equal; the 300 Ukrainian words survive with no speaker and no time"
    requirement: "SRC-007"
    verification:
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_every_encoding_gives_an_equal_transcript"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_speaker_lines.py#test_ukrainian_fixture_keeps_all_300_words"
        status: pass
  - id: D5
    description: "Comment 78 title rule with locked A1 and A2, header block, date order and meeting id fallback"
    requirement: "SRC-008"
    verification:
      - kind: unit
        ref: "tests/test_ingest_header.py#test_date_or_duration_line_is_never_the_title"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_header.py#test_line_with_a_real_word_may_be_the_title"
        status: pass
  - id: D6
    description: "Parse report fields, exact timed share, summary strings and EmptyTranscriptError for every empty input and reader"
    requirement: "SRC-009"
    verification:
      - kind: unit
        ref: "tests/test_ingest_report.py"
        status: pass
  - id: D7
    description: "100,000-character adversarial lines parse in under 1 s (T-35-04)"
    requirement: "SRC-006"
    verification:
      - kind: unit
        ref: "tests/test_ingest_header.py#test_long_adversarial_lines_parse_in_linear_time"
        status: pass

duration: 17min
completed: 2026-12-13
---

# Phase 35 Plan 02: Speaker-lines and paragraphs readers Summary

**`parse_transcript_bytes` reads a text transcript from raw bytes, chooses the speaker-lines or the paragraphs reader, and returns a `Transcript` with header, title, date and an SRC-009 parse report. No caller uses it yet, and the old `parse_txt`, `read_txt`, `parse_vtt` and `read_transcript` are unchanged.**

## Performance

- **Duration:** about 17 min
- **Started:** 2026-12-13T15:53:29Z
- **Completed:** 2026-12-13T16:10:09Z
- **Tasks:** 3
- **Files:** 8 (7 created, 1 modified)

## Accomplishments

- **Data model.** `Utterance.speaker` and `start_seconds` may be `None`, and `end_seconds` is a new last field. `ParseReport` is a new frozen dataclass. `Transcript` gains `header`, `date` and `report` with defaults, so every existing constructor call still works.
- **Decoding (SRC-007).** A UTF-8 BOM, a UTF-16 LE or BE BOM, or strict UTF-8. Bytes that are not valid UTF-8 raise `ValueError`. Lines split on CRLF, CR and LF only, so U+2028, U+0085 and form feed stay inside a line, and line numbers stay physical.
- **Speaker lines (SRC-006).** The parser accepts `[h:mm:ss]`, `[mm:ss]`, `(h:mm:ss)` and `(mm:ss)` lead marks, then `[name]: text`, `[name mark] text` or `name: text`. The `name:` search is bounded to 45 characters. Reserved words are matched on the casefolded last word and last two words. So `Keynote:` is a name, and `Meeting notes:` and `ACTION ITEMS:` are refused.
- **Readers (SRC-005, SRC-007, ING-001).** Speaker-lines is chosen when at least half of all non-blank lines are speaker lines. Lines before the first speaker line are the header. Later stray lines are appended to the previous utterance, and each line number is reported once. The paragraphs reader makes one speakerless, untimed utterance per blank-line block.
- **Title and date (SRC-008).** The title is a `#` header line, else the first header line that is not a date or duration (comment 78), else the meeting id. The date is the first valid ISO date in the header, else a date at the start of the file name, else the Drive time in UTC, else `None`.
- **Report (SRC-009).** `format_parse_report` prints the 35-D08 line, for example `reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=2 timed=3/5` for `turns.txt`. Zero utterances raise `EmptyTranscriptError` before a report exists.

## Locked title outcomes (for verify)

- **A1:** `2026-11-10T14:00:00Z`, `2026-11-10T14:00+02:00`, `2026-11-10T14:00:00.123456789-0330` and `a 2026-11-10T14:00Z` are date lines and never the title. The `T` and `Z` are removed only inside one ISO 8601 token (uppercase only, not followed by a letter or digit). So `2026-11-10t14:00:00z` and `2026-11-10T14:00:00Zulu` keep a real word and may be the title. These cases are pinned in `tests/test_ingest_header.py`.
- **A2:** `1 hr and 30` is the title in its case, because `and` is not in the comment 78 word set.

## Task Commits

1. **Task 1 (tracer): turns fixture from bytes to a reported transcript.** RED `b5b880f`, GREEN `7390c18`. Tracer gate: `<verify>` was re-run after GREEN (4 passed), then the full suite (1125 passed, 4 deselected), before Task 2 started.
2. **Task 2: labels, inline clocks, encodings and the Ukrainian sample.** RED `64554cf`, GREEN `1a6b8a0`.
3. **Task 3: header, title, date and the report, with linear-time guards.** RED `2b3afd0`, GREEN `bcab07a`.

## TDD Gate Compliance

Each task has a `test(35-02)` commit followed by a `feat(35-02)` commit. The RED evidence was JUnit XML from `pytest --junitxml`. `check tdd-red-evidence` returned `RED_EVIDENCE_OK` for all three. The tests import `from mnv import ingest` and use attribute access, so every RED failed inside a test body, not at collection.

- **Task 1:** the target was `test_turns_fixture_matches_its_hand_written_oracle`. It failed on `AttributeError: module 'mnv.ingest' has no attribute 'parse_transcript_bytes'`. All 4 new tests failed.
- **Task 2:** the target was `test_ukrainian_fixture_keeps_all_300_words`. It failed with `EmptyTranscriptError`, because there was no paragraphs reader yet. Six tests failed: five on the paragraphs reader, and `René Dupont:` on the combining-mark name rule. The other 106 cases passed at RED. They are guards for the Task 1 parser, which the plan's Task 1 action had already specified.
- **Task 3:** the target was `test_date_or_duration_line_is_never_the_title[2026-11-10T14:00:00Z]`. It failed on `assert transcript.title == 'Product sync'`, because the title was the date-time line itself. All four ISO token cases failed. The other 84 cases passed at RED as guards for the Task 1 and Task 2 code.

## Verification (observed)

- `uv run --offline --frozen pytest -q tests/test_ingest_header.py tests/test_ingest_report.py tests/test_ingest_speaker_lines.py`: **200 passed**.
- `uv run --offline --frozen pytest -q`: **1321 passed, 4 deselected** in 117.0s. The baseline before the plan was 1121 passed, 4 deselected, so this plan adds 200 tests.
- `uv run --offline --frozen ruff check .`: **All checks passed!**
- `uv run --offline --frozen pytest -q tests/test_ingest_txt.py tests/test_ingest_vtt.py tests/test_ingest_read_transcript.py`: green. Those files were not edited.
- Each `grep -c` acceptance check (`^def parse_transcript_bytes(`, `^class EmptyTranscriptError(ValueError)`, `^def format_parse_report(`, `^def meeting_id_from_name(`) returns 1.
- Timing guards: each 100,000-character line parses in about 0.01 s. The limit is 1.0 s.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Sequencing] The paragraphs reader moved from Task 1 to Task 2**
- **Found during:** Task 1
- **Issue:** Task 1 asks for the full reader choice, and Task 2 asks for the paragraphs reader, test first. Building paragraphs in Task 1 would make Task 2's RED pass on arrival.
- **Fix:** In Task 1's GREEN commit, the paragraphs branch returned no utterances, so it raised `EmptyTranscriptError`. Task 2's GREEN commit replaced it with the real reader. No caller uses the entry point yet, so nothing saw the interim state.
- **Commits:** 7390c18, 1a6b8a0

**2. [Rule 3 - Sequencing] Combining marks in names and the ISO token removal came later**
- **Found during:** Task 1
- **Issue:** Task 2's action adds combining marks to the name rule. Task 3's action finishes `_is_date_or_duration` with the ISO token removal.
- **Fix:** Task 1 shipped the name rule without marks and the plain word scan. Task 2 added the marks, and Task 3 added the ISO token removal. Each change has its own RED test.
- **Commits:** 1a6b8a0, bcab07a

**3. [Rule 1 - Test expectation] SRC-004 keeps `-` characters in the meeting id**
- **Found during:** Task 3 (before the RED commit)
- **Issue:** My first expectation for `"  Q4 -- plan__v2!.vtt"` was `q4-plan-v2`. The SRC-004 rule replaces runs of characters *other than* letters, digits and `-`, so the existing `--` stays.
- **Fix:** The expectation is now `q4----plan-v2`, the literal rule. The code was not changed.
- **Commit:** 2b3afd0

### Other notes

- `ukrainian.expected.json`: its `words` list is the whitespace split of `ukrainian.txt`, written by a one-off script that does not use ingest code. The plan names this split as the independent oracle for a file with no syntax. The other fields (reader, 8 utterances, null speaker and start, title `ukrainian`, empty header and appended lines) were typed by hand. `wc -w` confirms exactly 300 words.
- `turns.expected.json` also holds hand-written `speakers` and `starts` lists, which make the check stronger. `turns.txt` has 5 speaker lines of 9 non-blank lines. It uses a fifth label style, `[Ravi 1:30] text`.
- Header lines are stored with spaces and tabs stripped, and a `#` stays as typed (`# Weekly sync — 2026-11-03`). Blank means empty after stripping spaces and tabs.
- `ruff format` was run on the three new test files and on the new code in `ingest.py`. Old code was not reformatted.

### Not done by design

- No requirement was ticked in REQUIREMENTS.md. The shared-ID gate (`requirements.ready-ids`) blocked all six IDs (SRC-005 to SRC-009 and ING-001). Plans 35-03 to 35-07 also declare them and have no SUMMARY yet.

## Threat Flags

None. The plan's threat model covers the new surface: T-35-04 (ReDoS), with timing tests, and T-35-05 (silent mis-decode), with the invalid UTF-8 test. `ingest.py` stays an offline, pure library with no network, subprocess or file writes.

## Notes for later plans

- `READERS` grows in 35-04 (`whisper`, `webvtt`, `srt`) and becomes the full six-id tuple in 35-07 (`docx`).
- `parse_transcript_bytes` derives the meeting id from the file name with the SRC-004 rule. `index.py` and `store.py` use `Path.stem` as the meeting id (ING-003), so they must pass `meeting_id=path.stem` explicitly when they move to the new entry point (35-05, 35-06).
- The SRC-005 fixture test is per file here. A test that runs over every fixture can live in the later `tests/test_ingest_formats.py`.

## Self-Check: PASSED

- FOUND: src/mnv/ingest.py, tests/test_ingest_speaker_lines.py, tests/test_ingest_header.py, tests/test_ingest_report.py, tests/fixtures/formats/turns.txt, tests/fixtures/formats/turns.expected.json, tests/fixtures/formats/ukrainian.txt, tests/fixtures/formats/ukrainian.expected.json
- FOUND commits: b5b880f, 7390c18, 64554cf, 1a6b8a0, 2b3afd0, bcab07a
