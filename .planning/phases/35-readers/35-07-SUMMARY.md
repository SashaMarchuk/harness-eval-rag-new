---
phase: 35-readers
plan: "07"
status: complete
subsystem: ingest
tags: [src-005, src-006, src-007, src-008, src-009, ing-001, ing-002, docx, readers, fixtures, wrappers]

requires:
  - phase: 35-02
    provides: "parse_transcript_bytes, speaker-lines and paragraphs readers, header/title/date, format_parse_report"
  - phase: 35-03
    provides: "mnv.docx_text.docx_lines, tests/fixtures/formats/document.docx and its oracle"
  - phase: 35-04
    provides: "WebVTT, SRT and Whisper readers and their fixtures and oracles"
  - phase: 35-05
    provides: "index on read_transcript"
  - phase: 35-06
    provides: "store and layers on parse_transcript_bytes"
provides:
  - "READERS = ('docx', 'whisper', 'webvtt', 'srt', 'speaker-lines', 'paragraphs'), the final SRC-005 order"
  - "DOCX branch in parse_transcript_bytes: .docx name (any case) or format=docx, lazy docx_lines import"
  - "speaker-lines rule with no speaker line falls back to the paragraphs rule (DOCX and explicit format)"
  - "parse_txt, parse_vtt, read_txt, read_vtt and read_txt_dir as thin wrappers; the old regex readers are gone"
  - "tests/test_ingest_formats.py: six-fixture oracle, order conflicts, explicit choice, summary line, threads"
  - "tests/test_ingest_docx.py: DOCX reader through parse_transcript_bytes and read_transcript"
affects: [35-08, 36]

actuals:
  tokens: 14876   # chars/4 over the realized diff of src and tests (59,505 chars)
  tasks: 3
  commits: 9     # rev-list a7d5bae..c8d44a9: 7 code/test commits and 2 docs commits
plan_head_before: a7d5bae52ab137ab2605aafd7f3babef49bba18a
plan_head_after: c8d44a9fa85b6a9d3097b0f744210112cc10abb8

tech-stack:
  added: []
  patterns:
    - "Expected values come only from the hand-written oracles or are written by hand from the fixture text; no test builds an expected value by calling a reader"
    - "A heavy optional library is imported inside the one branch that needs it, and a subprocess test proves the module import stays light"

key-files:
  created:
    - tests/test_ingest_docx.py
    - tests/test_ingest_formats.py
  modified:
    - src/mnv/ingest.py
    - tests/test_ingest_txt.py
    - tests/test_ingest_vtt.py
    - tests/test_ingest_segments.py
    - tests/test_ingest_speaker_lines.py

key-decisions:
  - "35-D02 implemented: READERS is the final six-id SRC-005 tuple; the unknown-format ValueError lists all six"
  - "35-D13 implemented as 'speaker-lines rule when the DOCX has at least one speaker line, else paragraphs', not the 35-D12 threshold; the threshold would send document.docx (2 speaker lines of 7) to paragraphs and break its oracle"
  - "35-07: with no speaker line at all, the speaker-lines rule reads the lines with the paragraphs rule and keeps its reader id; there is no first speaker line, so no header (SRC-008), and no text is lost (SRC-007)"
  - "35-07: an explicit format wins over the .docx name; only format=docx or (no format and a .docx name) reads DOCX"
  - "35-D09 implemented: parse_txt/parse_vtt encode the string as UTF-8 (parse_vtt with format=webvtt); read_txt/read_vtt are read_transcript, so a .vtt file without a WEBVTT first line is chosen by content"

patterns-established:
  - "A rewritten old test keeps its function name and states the requirement that forces the new outcome in its docstring"

requirements-completed: [SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-001, ING-002]  # reader side complete. The shared-ID gate ticked SRC-005 to SRC-009 and ING-001 in REQUIREMENTS.md; ING-002 waits for plan 35-08. The SRC-005 and SRC-009 clauses on the source format field, mnv add --format and the sync/add summary line stay open on ticket #77 (acceptance check 11).

coverage:
  - id: D1
    description: "document.docx read through read_transcript and parse_transcript_bytes gives every value of document.expected.json; .DOCX counts as .docx; a speakerless DOCX uses the paragraphs rule; an empty or non-DOCX file is refused; import mnv.ingest does not load docx"
    requirement: SRC-005
    verification:
      - kind: unit
        ref: "tests/test_ingest_docx.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "Each of the six fixtures, read without a format, matches its hand-written oracle (reader, count, first speaker and start, words in order, title, date, header, appended lines), and the six oracles cover exactly the six reader ids"
    requirement: SRC-005
    verification:
      - kind: unit
        ref: "tests/test_ingest_formats.py#test_fixture_matches_its_oracle_without_a_format"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_formats.py#test_every_reader_keeps_exactly_one_fixture"
        status: pass
    human_judgment: false
  - id: D3
    description: "SRC-005 order conflicts and explicit choice: WebVTT in .txt, segments JSON in .vtt, SRT in .txt, JSON without segments, .docx name first, every id accepted by name, unknown id lists all six, forced webvtt and speaker-lines keep the text"
    requirement: SRC-005
    verification:
      - kind: unit
        ref: "tests/test_ingest_formats.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "format_parse_report(read_transcript(path).report) equals the line built from each oracle"
    requirement: SRC-009
    verification:
      - kind: unit
        ref: "tests/test_ingest_formats.py#test_summary_line_through_the_reader_interface"
        status: pass
    human_judgment: false
  - id: D5
    description: "Reading all six fixtures from 8 threads, 5 rounds, equals the sequential read"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_formats.py#test_readers_give_the_same_results_from_eight_threads"
        status: pass
    human_judgment: false
  - id: D6
    description: "Old helpers are thin wrappers; old reader rows rewritten to the SRC-005 to SRC-009 and ING-002 outcomes with citations; no test function removed"
    requirement: ING-002
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_vtt.py"
        status: pass
      - kind: other
        ref: "uv run --offline --frozen pytest -q (1478 passed, 4 deselected)"
        status: pass
    human_judgment: false

duration: 22min
completed: 2026-12-13
---

# Phase 35 Plan 07: DOCX reader, six-fixture oracle and thin legacy wrappers Summary

**DOCX files are now read by their `.docx` name through the shared speaker-lines and paragraphs rules, and `READERS` holds the final six ids in SRC-005 order. All six readers are checked against their hand-written oracles through `read_transcript`. The old regex readers are gone: `parse_txt`, `parse_vtt`, `read_txt`, `read_vtt` and `read_txt_dir` are thin wrappers over the new readers.**

## Performance

- **Duration:** about 22 min
- **Started:** 2026-12-13T17:33:07Z
- **Completed:** 2026-12-13T17:54:51Z
- **Tasks:** 3
- **Files modified:** 7 (2 created, 5 modified)

## Accomplishments

- `parse_transcript_bytes` reads DOCX before any decoding. This happens when the file name ends in `.docx` (any case) and no format is named, or when `format="docx"`. `docx_lines` is imported inside `_read_docx` only, so `import mnv.ingest` does not load python-docx or lxml. A subprocess test proves it.
- `READERS == ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")` (35-D02). The unknown-format error lists all six.
- `tests/test_ingest_formats.py` pairs each `*.expected.json` with its fixture. With no format, it checks the reader, count, first speaker and start, words in order, and every optional key the oracle has. It also checks the order conflicts, the explicit choice and the `format_parse_report` line. A last test reads every fixture from 8 threads, 5 rounds each.
- The old helpers are wrappers (35-D09). `UTTERANCE_RE`, `CUE_TIMING_RE`, `TAG_RE`, `_cue_to_utterance`, the `html.unescape` calls and `ingest.UNKNOWN_SPEAKER` are removed. `VOICE_RE` stays, because the caption reader uses it. No `src` or `tests` file imported a removed name except `tests/test_ingest_vtt.py`. It now uses `mnv.search.UNKNOWN_SPEAKER`.

## Task Commits

1. **Task 1 (tracer): DOCX through read_transcript.** RED `f207e08`, GREEN `1948523`. Tracer gate: the Task 1 `<verify>` re-ran after GREEN (20 passed). Auto mode is off and human-verify is end-of-phase, so no checkpoint was raised.
2. **Task 2: six-fixture oracle, order, explicit choice, summary, threads.** RED `d19cf0e` (one failing regression test), FIX `f007301`.
3. **Task 3: thin wrappers and rewritten old tests.** RED `3ee0e56`, GREEN `653bf4c`. A follow-up test commit `c8d44a9` restored exact whole-transcript equality in `test_same_shape_as_txt` (see below).
4. **Docs:** `5a23462` (SUMMARY and deferred items), `12f921b` (STATE, ROADMAP, REQUIREMENTS).

## TDD Gate Compliance

- **RED Task 1:** target `tests/test_ingest_docx.py::test_docx_fixture_matches_its_oracle_through_read_transcript`, exit 1 (JUnit). `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK`. Semantic assessment: the target ran and failed on the missing behaviour. With no DOCX branch, `_decode` read the zip bytes as UTF-8 and raised `UnicodeDecodeError`. There was no setup, import or collection fault.
- **GREEN Task 1:** `1948523`. Task 1 verify: 20 passed.
- **RED Task 2:** target `tests/test_ingest_formats.py::test_speaker_lines_format_on_text_without_speaker_lines_keeps_every_word`, exit 1, `RED_EVIDENCE_OK`. Semantic assessment: `read_transcript(ukrainian.txt, format="speaker-lines")` raised `EmptyTranscriptError`, because every line became header. The other 31 tests in the file passed at RED, because they pin behaviour that plans 35-02 to 35-04 and Task 1 already built.
- **GREEN Task 2:** `f007301` (fix). The file then gave 32 passed.
- **RED Task 3:** target `tests/test_ingest_txt.py::test_non_matching_lines_skipped`, exit 1, `RED_EVIDENCE_OK`. Semantic assessment: the old regex `parse_txt` returned 3 utterances and dropped lines 4, 7, 8 and 9. SRC-006 and SRC-007 require 4 utterances with appended lines (4, 7, 9). In total, 39 of the 51 rows in the two files failed against the old reader.
- **GREEN Task 3:** `653bf4c`. The two files then gave 51 passed.
- The expected values in the rewritten rows were worked out by hand from the rules before the wrappers existed. All 51 held on the first run against the wrappers.

## Rewritten old tests (requirement that forces each change)

`tests/test_ingest_txt.py` (17 test functions before and after):
- `test_timestamp_and_speaker`: Marco's text gains the appended junk line (SRC-007).
- `test_non_matching_lines_skipped`: 4 utterances. `[0:01:02] Short:` is a speaker line (SRC-006). The junk, `[bad]` and no-colon lines are appended, with report `(4, 7, 9)` (SRC-007, SRC-009). SAMPLE has 4 speaker lines among 8 non-blank lines, so it meets the SRC-005 threshold.
- `test_file_order`: `[62, 5, 62, 3723]` (SRC-006).
- `test_no_title`: the late `# Late title` is the title and the header (SRC-008). The first case is unchanged.
- `test_later_hash_line_is_skipped`: the unchanged input has 1 speaker line of 3, so it is read as paragraphs and both lines are kept as one block (SRC-005, SRC-007). A new input with 2 of 4 speaker lines shows that the later `#` line is appended and reported as line 3.
- `test_empty_speaker_or_text_skipped`: no line is a speaker line (SRC-006). The four lines are kept as one text block, not dropped (SRC-007).
- `test_long_line_without_colon_is_skipped`: the text is kept, and reading takes under 1.0 s (SRC-007).
- `test_dir_reads_only_txt`, `test_dir_ignores_non_txt_entries_without_checking_file_type`: the file selection is unchanged. The Transcript now carries its header, report and meeting-id title (SRC-008, SRC-009).
- Unchanged: the weekly-sync scenario, the Marco 62 s line, the data folder, the title row, the timestamp range, lenient spacing, the BOM and invalid UTF-8.

`tests/test_ingest_vtt.py` (27 test functions before and after):
- `test_incident_retro_scenario`: the title is the meeting id `2026-11-17-incident-retro`, and the date 2026-11-17 comes from the file name (SRC-008). The cue end times are read (SRC-005).
- `test_cue_without_voice_tag_is_unknown`: the untagged cue has speaker `None`. The constant check is now `mnv.search.UNKNOWN_SPEAKER == "Unknown"` (ING-002). `Omar: I think so.` gives speaker `Omar` (SRC-006).
- `test_same_shape_as_txt`: WebVTT and TXT agree on title, speaker, start and text. Each side is also compared as a whole Transcript, written by hand: the WebVTT side has end times 5.0 and 63.0 and reader `webvtt`, and the TXT side has no end times and reader `speaker-lines` (SRC-005, SRC-009). Both files read from disk have the meeting-id title `meeting` (SRC-008). The first rewrite in `3ee0e56` compared only those four fields. `c8d44a9` restored the exact comparison, so the row states the new outcome exactly.
- `test_full_sample_gives_expected_utterances`, `test_multiline_text_and_settings`, `test_empty_cue_skipped_and_nameless_voice`, `test_entities_decoded_after_tag_strip`: the speaker is `None` (ING-002), and end times are added (SRC-005).
- `test_header_identifier_and_meta_blocks`: files with only STYLE/REGION or only NOTE blocks raise `EmptyTranscriptError` (SRC-009). Speakers are `None` and end times are added.
- `test_adjacent_cues_stay_separate`: the 0 s gap merges into `one two` (SRC-007). A new case with a gap of exactly 2 s keeps two utterances.
- `test_empty_and_header_only_input`: empty and header-only input raises `EmptyTranscriptError` (SRC-009). The single cue compares a full Transcript with its report.
- `test_malformed_cue_skipped`: the text of the malformed cues is kept as one speakerless, untimed utterance, with appended lines `(7, 10, 12, 13, 16, 19)` (SRC-007). Lines that hold `-->` are dropped as syntax (35-D15).
- `test_adversarial_lines_are_fast`: the speaker is `None` (ING-002). The time limit is unchanged.
- `test_long_timing_lines_are_fast`: the speaker is `None` (ING-002). The two blocks that are not cues keep their text (SRC-007).
- `test_bom_is_stripped`: `read_vtt` chooses by content (SRC-005, 35-D09). The headerless file is one paragraph, and a BOM left in place would show in its text. A second case with a WEBVTT header reads as webvtt, which only works when the BOM is removed (SRC-007).
- End-time-only rewrites (SRC-005): `test_several_speakers_and_text`, `test_voice_tag_speaker_and_text`, `test_header_is_optional`, `test_whitespace_only_line_separates_cues`, `test_cue_identifiers_can_start_with_style_or_region`, `test_several_voices_in_one_cue_give_one_utterance`, `test_classes_and_inline_tags`, `test_cue_order_kept_and_equal_starts`, `test_unicode_separators_do_not_end_cue`.
- Unchanged: `test_start_time_truncates_and_short_form`, `test_timestamp_not_range_checked`, `test_line_endings_crlf_and_cr`, `test_invalid_utf8_raises`.

Also forced by 35-D02 (SRC-005): the `READERS` assertions in `tests/test_ingest_segments.py::test_readers_follow_the_src005_order` and `tests/test_ingest_speaker_lines.py::test_unknown_reader_name_is_refused` now expect `docx` first.

## Pending on #77

Ticket #76 (readers) acceptance check 11 is **PENDING on ticket #77** (phase 36, synced sources). This plan does not implement it:
1. the `format` field in a source config;
2. `mnv add --format`;
3. one parse-report line per file in `mnv sync` and `mnv add`.

This phase stops at the reader interface: `format=` on `read_transcript` / `parse_transcript_bytes`, and `format_parse_report`. Both are tested here.

## Known limitation (35-D16)

The DOCX reader reads only body paragraphs, as `Document.paragraphs` returns them. Text in table cells and in tracked changes (`w:ins` / `w:del`) is not read. Plan 35-03 recorded this as a candidate new ticket.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The plan's DOCX rule contradicts the DOCX oracle**
- **Found during:** Task 1
- **Issue:** 35-D13 says to run the speaker-lines rule "when the 35-D12 threshold holds". `document.docx` has 7 non-blank lines and only 2 speaker lines (`Duration: 42 min` is not one, because `duration` is reserved). The threshold fails (4 < 7), so the fixture would go to the paragraphs rule. That breaks the hand-written oracle and the first must-have truth (Anna, 5, three header lines, appended 5 and 7).
- **Fix:** DOCX uses the speaker-lines rule when there is at least one speaker line, else the paragraphs rule, as RESEARCH Pattern 5 / A7 and SRC-008 describe. The oracle was not edited.
- **Files modified:** `src/mnv/ingest.py`
- **Commits:** `1948523`, then `f007301` moved the fallback into `_read_speaker_lines`

**2. [Rule 1 - Bug] format="speaker-lines" lost all text of a file without speaker lines**
- **Found during:** Task 2
- **Issue:** `_read_speaker_lines` put every line before the first speaker line into the header. With no speaker line, every line became header and the read raised `EmptyTranscriptError`. The must-have says this read "still reads".
- **Fix:** with no speaker line, `_read_speaker_lines` uses the paragraphs rule. The reader id stays `speaker-lines`. Auto-detection never reaches this case, because it picks speaker-lines only when at least half of the lines qualify. The fallback therefore changes only explicit `format="speaker-lines"` and DOCX.
- **Regression test:** `tests/test_ingest_formats.py::test_speaker_lines_format_on_text_without_speaker_lines_keeps_every_word`
- **Files modified:** `src/mnv/ingest.py`
- **Commit:** `f007301`

**3. [Rule 2 - Defined outcome] Explicit format versus the .docx name**
- **Found during:** Task 1
- **Issue:** the action text says ".docx suffix or format == docx", but the must-have says an explicit format always wins.
- **Fix:** DOCX is read when `format == "docx"`, or when no format is named and the name ends in `.docx`. Pinned by `test_explicit_format_wins_over_the_docx_name`.
- **Commit:** `1948523`

**4. [Rule 3 - Tests not listed] Two READERS assertions**
- `tests/test_ingest_segments.py` and `tests/test_ingest_speaker_lines.py` asserted the five-id tuple. Both now expect the six ids (35-D02), and their docstrings say so. Commit `f207e08`.

---

**Total deviations:** 4 (2 bugs fixed, 1 outcome defined, 2 test files not listed). **Impact:** the six oracles pass unedited. Only plan files and the two `READERS` assertions changed.

## Open points

- **A `.vtt` file without a `WEBVTT` first line is not read as WebVTT by `read_vtt`.** ING-002 says the system "SHALL read a `.vtt` transcript". SRC-005 chooses WebVTT by the `WEBVTT` first line, and 35-D09 makes `read_vtt` the same as `read_transcript`. So a headerless `.vtt` file is read as speaker lines or paragraphs, and its timing lines stay as text. `mnv index` and `mnv ingest` already behaved this way after plans 35-05 and 35-06. `parse_vtt` still forces WebVTT, so `test_header_is_optional` holds. `test_bom_is_stripped` pins the outcome for a file. If a person reads ING-002 as "the `.vtt` suffix means WebVTT", the fix is one line in `read_vtt` (`format="webvtt"`). It needs a person's decision, so it is not changed here.
- **A real DOCX read with a text format fails while decoding.** An explicit format wins over the `.docx` name. So `format="paragraphs"` on real DOCX bytes decodes the zip as UTF-8 and raises `UnicodeDecodeError`, a ValueError. No test pins this case. Phase 36 (`mnv add --format`) should decide whether that error is the wanted outcome.

## Issues Encountered

- One full-suite run after the Task 2 fix gave 1 failed and 1477 passed. The failure was `tests/test_command_provider.py::test_timeout_stops_launcher_work_before_queued_command[reparented-group]`. It passed in 5 of 5 targeted re-runs and in the next two full runs (1478 passed each). It is a timing-sensitive provider test (real subprocesses with 2 s and 5 s deadlines) that this plan did not touch. It is likely the unidentified failure seen once during plan 35-06. It is logged in `.planning/phases/35-readers/deferred-items.md`, so it is not ignored.

## Verification

- `uv run --offline --frozen pytest -q tests/test_ingest_docx.py tests/test_docx_text.py`: 20 passed.
- `uv run --offline --frozen pytest -q tests/test_ingest_formats.py`: 32 passed. Collect-only lists 6 fixture-oracle cases, and `ls tests/fixtures/formats/*.expected.json | wc -l` gives 6.
- `uv run --offline --frozen pytest -q tests/test_ingest_txt.py tests/test_ingest_vtt.py tests/test_chunking.py tests/test_meeting_layer.py`: 104 passed.
- `grep -c 'from mnv.docx_text import docx_lines' src/mnv/ingest.py`: 1, indented inside `_read_docx`. The six-id tuple grep gives 1.
- Comment lines filtered out of `src/mnv/ingest.py`: `^UTTERANCE_RE` 0, `^UNKNOWN_SPEAKER` 0, `html.unescape` 0.
- No test function was dropped. All 17 old `def test_` names in `test_ingest_txt.py` and all 27 in `test_ingest_vtt.py` are each found once. They were checked against `git show HEAD:<file>` copies saved before the rewrite.
- Full gate: `uv run --offline --frozen pytest -q`: **1478 passed, 4 deselected**. `uv run --offline --frozen ruff check .`: **All checks passed!**

## Known Stubs

None.

## Threat Flags

None. T-35-15 (reader confusion) is mitigated: there is one fixed SRC-005 order, an explicit format is checked against `READERS`, and the conflict tests cover it. T-35-16 (heavy import) is mitigated: the lazy import is proven by the subprocess test. No package was added.

## Next Phase Readiness

- Plan 35-08 (screenshots for PRC-001) can run. This plan changed no page.
- Phase 36 (ticket #77) can name the six reader ids in source configs and call `format_parse_report` for the per-file sync/add line.

## Self-Check: PASSED

- Commits found in HEAD: f207e08, 1948523, d19cf0e, f007301, 3ee0e56, 653bf4c, c8d44a9 (code and tests), 5a23462, 12f921b (docs).
- Created files exist: `tests/test_ingest_docx.py`, `tests/test_ingest_formats.py`. `tests/test_no_local_paths.py` passes in the full gate.
