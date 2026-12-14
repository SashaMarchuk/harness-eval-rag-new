---
phase: 37-wire-readers-into-sync-and-add
plan: "02"
subsystem: sources
tags: [sync, readers, parse-report, folder-source]

requires:
  - phase: 37-01
    provides: "`parse_summary`, `parse_error_reason`, the `parsed` line contract and the source `format` allow-list"
provides:
  - "`_sync_folder` reads each accepted file with the source `format` reader, or else the SRC-005 order"
  - "`_record(..., summary=...)`: an optional keyword; the `parsed` line follows a successful status line"
  - "Folder sync error line for a file the reader cannot read: a new key gets no row and no cache copy, an existing row keeps its data with status `error`"
affects: [37-03]

actuals:
  tokens: 8700
  tasks: 2
  commits: 3
plan_head_before: b8fa38581756414d12a7ab89d1f37aa8942e4e78
plan_head_after: fc1e0ab045ee5675394ad42345f9a42739bf220b

tech-stack:
  added: []
  patterns:
    - "Parse in memory after the read and before `_record`, in its own `except ValueError`, outside the `RECORD_ERRORS` try"
    - "`present.add(label)` stays before the read and the parse, so a file that fails to read is never treated as gone"

key-files:
  created: []
  modified:
    - src/mnv/sources.py
    - tests/test_cli_sync.py
    - tests/test_sources_config.py
    - tests/test_cli_add.py
    - tests/test_gdrive.py

key-decisions:
  - "37-02: folder sync parses each accepted file with parse_summary(content, filename=part, format=source.format) before _record; a ValueError is an error line plus _mark_error, so a new key gets no row and an existing row keeps sha256, cache copy and meeting id"
  - "37-02: _record takes an optional keyword summary and appends the parsed line only after a successful status line; _sync_drive still calls it without summary until 37-03"

patterns-established:
  - "Every `new`, `changed` or `unchanged` folder line is followed directly by its `parsed` line; `error`, `removed` and `skipped` lines get none"

requirements-completed: [SRC-005, SRC-009, SRC-004]

coverage:
  - id: D1
    description: "A source format chooses the folder reader; without it, the SRC-005 order runs; the row format follows the config"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_source_format_chooses_the_reader"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_reads_each_fixture_with_the_detected_reader"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_stores_source_format"
        status: pass
    human_judgment: false
  - id: D2
    description: "mnv sync prints one parsed line directly after each new, changed or unchanged folder line, in the existing order"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_twice_reports_new_then_unchanged"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_lists_removed_lines_last"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_identical_files_get_two_ids"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_control_characters_in_names"
        status: pass
    human_judgment: false
  - id: D3
    description: "A file with zero utterances, undecodable bytes, or bytes the named reader cannot read is an error line with exit 1; a new key gets no row and no cache copy"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_suffix_edges"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_undecodable_file_is_an_error_line"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_docx_format_on_a_text_file_is_an_error_line"
        status: pass
    human_judgment: false
  - id: D4
    description: "A synced file that later fails to read keeps its row, sha256, cache copy, meeting id and first_sync, with status error, and is never marked removed"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_file_that_becomes_empty_keeps_its_row"
        status: pass
    human_judgment: false
  - id: D5
    description: "Reading files changes no meeting id: weekly-sync, нарада, weekly-sync-57ea6b9d and weekly-sync-c77a0954 are unchanged"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_id_clash_across_two_sources"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_folder_move_gets_new_key_and_clash_id"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_unicode_names_keep_letters"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_id_clash_with_a_synced_meeting"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-14
status: complete
---

# Phase 37 Plan 02: Wire readers into folder sync Summary

**`mnv sync` now reads every accepted file of a folder source with the source `format` reader, or else the SRC-005 order. Each read file gets one `parsed` summary line right after its status line. A file the reader cannot read gets an `error` line and exit 1. A new file gets no row and no cache copy, and an existing row keeps its data with status `error`.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-14T00:39:50Z
- **Completed:** 2026-12-14T00:46:24Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- `_sync_folder` calls `parse_summary(content, filename=part, format=source.format)` after the read and before `_record`. The parse has its own `except ValueError`. It prints `error`, source, label and `parse_error_reason(exc)`, then calls `_mark_error` inside `suppress(sqlite3.Error)`.
- `present.add(label)` still comes before the read and the parse. So a file that fails to read is never marked `removed`.
- `_record` takes the keyword `summary`. It appends `format_line("parsed", ...)` only after a successful status line, so a write error gets no `parsed` line.
- `record_entry`, `_remove_missing`, `walk_folder` and `_sync_drive` are unchanged. Drive output stays the same until plan 37-03.
- 34 existing tests in four test files gained their `parsed` lines in exact output lists, 30 of them in tests/test_cli_sync.py. There is one new tracer test and four new edge tests. The test_cli_sync.py count went from 44 to 49 tests.

## Task Commits

1. **Task 1: End-to-end `mnv sync` reads each folder file with the source reader and prints the summary** (tracer)
   - RED `f0d5703` (test), GREEN `7b7eacd` (feat)
2. **Task 2: Pin the SRC-005 order and the SRC-009 error cases through `mnv sync`**
   - `fc1e0ab` (test)

## TDD Evidence

- **Task 1 RED:** 35 of 160 tests failed in the four test files (the 34 migrated tests and the tracer). The target `test_sync_source_format_chooses_the_reader` printed only the `new` line and no `parsed` line. `test_sync_suffix_edges` failed on exit 0 vs 1, because the empty file was still accepted. The JUnit report had `errors="0"`, and the classifier gave RED_EVIDENCE_OK. Semantic assessment: every failure was the planned missing behavior. There were no import, collection or fixture errors.
- **Task 1 GREEN:** the three tracer tests passed (3 passed). The five-file run gave 175 passed. The full suite gave 1701 passed, 4 deselected, and `ruff check .` was clean. Every hand-written summary from the plan's table matched the real output, so no constant changed.
- **Tracer gate (Task 1):** auto mode is off and `<verify>` is automated-only (end-of-phase mode). The verify command was re-run after the feat commit and passed (3 passed). Expansion went ahead with no checkpoint.
- **Task 2:** the plan says these four tests pin behavior Task 1 built, and its `<files>` lists only the test file. So there is no RED commit of its own and no feat commit; the tests passed on the first run. To show they are not vacuous, they were run against the pre-Task-1 `sources.py` from `f0d5703`, and all 4 failed. The file was then restored with `git checkout -- src/mnv/sources.py`.

## Files Created/Modified
- `src/mnv/sources.py`: module docstring cites SRC-005 and SRC-009; the `_record` keyword `summary` and the `parsed` line; the `_sync_folder` parse step.
- `tests/test_cli_sync.py`: `json`, `shutil`, `FORMATS`, `SPEAKER_ONE`, `PARAGRAPH_ONE`, `WEBVTT_ONE` and `FIXTURE_SUMMARIES` (all hand-written). 30 existing tests migrated (including the D-03 rewrite of `test_sync_suffix_edges`), plus the D-03 input edits (`sub/b.vtt` cue, README.md text). Five new tests.
- `tests/test_sources_config.py`: `SPEAKER_ONE`; two sync lists gain the `parsed` line.
- `tests/test_cli_add.py`: the `mnv sync` list of `test_add_id_clash_with_a_synced_meeting` gains the `parsed` line.
- `tests/test_gdrive.py`: `SPEAKER_ONE` (for 37-03); the folder source in `test_drive_without_extra_is_one_error_line` gains the `parsed` line.

## Decisions Made
The plan was followed as written. The expected summaries are hand-written constants from the plan's table. The tests read only the `"reader"` key from each `*.expected.json` oracle. `tests/test_cli_sync.py` never calls `parse_transcript_bytes` or `format_parse_report`.

## Deviations from Plan

None. The plan was executed exactly as written.

## Issues Encountered
None.

## Accepted cost (T-37-08, RESEARCH Pitfall 7)
Every accepted file is now parsed on every sync, unchanged files included (D-06). DOCX files go through python-docx and lxml each time. No sha256-based skip was added, because it would break D-06. This was not measured.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

Ready for 37-03 (Drive sync):
- `_sync_drive` still calls `_record` without `summary`. 37-03 adds the parse step there, passes `filename=None` for Google Docs, and makes `summary` required.
- `tests/test_gdrive.py` now holds the `SPEAKER_ONE` constant for 37-03 to reuse.

## Self-Check: PASSED
- All 5 modified files exist. Commits f0d5703, 7b7eacd and fc1e0ab are ancestors of HEAD.
- Acceptance greps in `src/mnv/sources.py`: `summary=summary` 1, `"parsed"` 1, `filename=part` 1. `present.add(label)` comes before `parse_summary(` in `_sync_folder`. `record_entry` has no `summary` parameter.
- Acceptance greps in the tests: tests/test_cli_sync.py has 59 lines with `parsed`, 49 tests collected, and 3 `expected.json` references. It has 0 reader calls. None of the four test files has a skip or xfail marker.
- Plan verification: the 6 test files plus tests/test_no_local_paths.py gave 272 passed. `ruff check .` is clean. The full suite gave 1705 passed, 4 deselected.
- PRC-001 does not apply: no HTML, CSS, JS, template, static file or web module changed.
