---
phase: 37-wire-readers-into-sync-and-add
plan: "03"
subsystem: sources
tags: [sync, readers, parse-report, gdrive-source, docs]

requires:
  - phase: 37-01
    provides: "`parse_summary`, `parse_error_reason`, the `parsed` line contract and the source `format` allow-list"
  - phase: 37-02
    provides: "the folder parse step, `_record(..., summary=...)` as an optional keyword, the `SPEAKER_ONE` constant in tests/test_gdrive.py"
provides:
  - "`_sync_drive` reads each accepted Drive file and exported Google Doc with the source `format` reader, or else the SRC-005 order"
  - "Google Docs are parsed with `filename=None`; every other Drive file passes its own name"
  - "`_record` takes `summary` as a required keyword-only `str`; the `parsed` line always follows a successful status line"
  - "README.md line 21 describes the reader choice, the `parsed` line and the zero-utterance error"
  - "STATE.md: the three `pending_checks` rows and the ticket #77 bullet resolved by phase 37 (ticket #93)"
affects: [phase-37-verification]

actuals:
  tokens: 4610
  tasks: 2
  commits: 4
plan_head_before: e8b564a4fb774365ecec195fc9b972d9b3e3382f
plan_head_after: e4080c2f160e67a33cb67d926ee3f98736c9d70a

tech-stack:
  added: []
  patterns:
    - "Drive parse step copies the folder one: parse after the fetch, own `except ValueError`, error line plus `_mark_error`, then `_record(..., summary=summary)`"
    - "`present.add(item.id)` stays before the fetch and the parse, so a Drive file that fails to read keeps its row"

key-files:
  created: []
  modified:
    - src/mnv/sources.py
    - tests/test_gdrive.py
    - README.md
    - .planning/STATE.md

key-decisions:
  - "37-03: a Google Doc is parsed with filename=None, so a Doc titled *.docx reads as its exported text; every other Drive file passes item.name, so a real .docx file is still detected by name (RESEARCH A1, narrows D-04 for Docs only)"
  - "37-03: _record now requires summary as a keyword-only str; both call sites pass it, and the parsed line always follows a successful status line"
  - "37-03: a Drive file with zero utterances or other reader errors is an error line plus _mark_error: a new key gets no row and no cache copy, an existing row keeps sha256, cache copy and meeting id"

patterns-established:
  - "Every `new`, `changed` or `unchanged` Drive line is followed directly by its `parsed` line; `error`, `removed` and `skipped` Drive lines get none"

requirements-completed: [SRC-005, SRC-009, SRC-004]

coverage:
  - id: D1
    description: "mnv sync on a Drive source prints one parsed line after each new, changed or unchanged Drive line"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_source_exports_doc_and_downloads_vtt"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_cache_write_failure_does_not_stop_the_others"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_listing_failure_removes_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_skips_shortcuts_other_google_files_and_unaccepted_names"
        status: pass
    human_judgment: false
  - id: D2
    description: "A Drive source format reaches the reader; the row stores it"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_source_format_chooses_the_reader"
        status: pass
    human_judgment: false
  - id: D3
    description: "A Google Doc is read as its exported text whatever its title; a real .docx Drive file is still detected by name"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_doc_named_like_a_docx_file_is_read_as_text"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_docx_file_is_detected_by_its_name"
        status: pass
    human_judgment: false
  - id: D4
    description: "A Drive file with zero utterances is a named error line with exit 1; a new key gets no row or cache copy; an existing row keeps its data with status error and is not removed"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_file_without_utterances_is_an_error_line"
        status: pass
    human_judgment: false
  - id: D5
    description: "A Drive rename keeps the row and the meeting id, now with its parsed lines"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_rename_keeps_row_and_meeting_id"
        status: pass
    human_judgment: false
  - id: D6
    description: "README.md line 21 and STATE.md (D-08) match the shipped behaviour"
    verification:
      - kind: command
        ref: "grep -c 'blocked by #76' .planning/STATE.md == 0; grep -c 'resolved by phase 37 (ticket #93)' .planning/STATE.md >= 4"
        status: pass
      - kind: unit
        ref: "tests/test_config_docs.py#test_readme_configuration_table_matches_loader"
        status: pass
    human_judgment: true
    rationale: "Whether the README prose reads clearly is a reader judgment; the greps only prove the old claim is gone and the reader names are present"

duration: 8min
completed: 2026-12-14
status: complete
---

# Phase 37 Plan 03: Wire readers into Drive sync and close the phase Summary

**`mnv sync` now reads every accepted Google Drive file and exported Google Doc with the source `format` reader, or else the SRC-005 order, and prints a `parsed` line after each status line. A Doc is always read as text, even when its title ends in `.docx`. A Drive file with no utterances is an `error` line with exit 1, and an existing row keeps its data. README.md and the stale STATE.md checks now match this behaviour.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-14T00:49:59Z
- **Completed:** 2026-12-14T00:58:00Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- `_sync_drive` calls `parse_summary(content, filename=None if item.mime_type == gdrive.DOC_MIME else item.name, format=source.format)` after the fetch and before `_record`. A `ValueError` gives an `error` line with `parse_error_reason(exc)`, then `_mark_error` inside `suppress(sqlite3.Error)`.
- `present.add(item.id)` still comes before the fetch and the parse. So a Drive file that fails to read is never marked `removed`.
- `_record` now requires `summary: str` as a keyword. The `is not None` branch is gone, so the `parsed` line always follows a successful status line. A write error still gets no `parsed` line.
- tests/test_gdrive.py: 11 existing tests now expect the `parsed` lines in their exact output lists. Two of them, the D-03 tests, now use one-cue WebVTT bytes (`CUE`). There are four new tests. The file went from 22 to 26 tests.
- README.md line 21: `format` names one of the six readers. Without it the reader is detected, and any other name is a configuration error. `mnv sync` and `mnv add` print a `parsed` line, and a file with no utterances is an error. The "stored as given" claim is gone.
- `.planning/STATE.md` (D-08): the three `pending_checks` rows now read `resolved by phase 37 (ticket #93)` and name their covering tests. The ticket #77 bullet in Blockers/Concerns says the same.

## Task Commits

1. **Task 1: End-to-end Drive sync reads each Drive file and Google Doc with the source reader and prints the summary** (tracer)
   - RED `5e54316` (test), GREEN `f4aa5bd` (feat)
   - Added test `e4080c2` (test): a Word file in Drive is still detected by its `.docx` name (see Deviations)
2. **Task 2: Close the phase: README line 21, the stale pending checks in STATE.md, and the full gates**
   - `a7ccdc6` (docs)

## TDD Evidence

- **Task 1 RED:** `pytest tests/test_gdrive.py` gave 14 failed and 11 passed. The 14 are the 11 migrated tests and the 3 new tests. The JUnit report was classified `RED_EVIDENCE_OK` (target `test_drive_source_format_chooses_the_reader`). Semantic assessment: every failure was the planned missing behaviour. Ten migrated tests and two new tests missed only their `parsed` line. The authorized-user test failed on `len(out) == 4`. `test_drive_file_without_utterances_is_an_error_line` failed on exit 0 vs 1, because the empty file was still recorded. There were no import, collection or fixture errors.
- **Task 1 GREEN:** the three new tests passed (3 passed). The six-file verify run gave 273 passed, and `ruff check src/mnv tests` was clean after the ISC004 fix. Every hand-written summary from the plan's table matched the real output, so no constant changed.
- **Tracer gate (Task 1):** auto mode is off. `<verify>` is automated-only (end-of-phase mode). The verify command was re-run after the feat commit and passed (3 passed). Expansion went ahead with no checkpoint.
- **Mutation checks on the Doc rule:** with `filename=None` for every Drive file, only `test_drive_docx_file_is_detected_by_its_name` fails. With `filename=item.name` for every Drive file, only `test_drive_doc_named_like_a_docx_file_is_read_as_text` fails. `src/mnv/sources.py` was restored with `git checkout` after each check.

## Files Created/Modified
- `src/mnv/sources.py`: the `_sync_drive` parse step, with the A1 comment. `_record` now requires the `summary` keyword.
- `tests/test_gdrive.py`: new constants `FORMATS`, `VTT_ANNA`, `WEBVTT_ONE`, `CUE` and `DOCX` (all hand-written). 11 tests migrated and four tests added.
- `README.md`: line 21 prose only. The key table is unchanged.
- `.planning/STATE.md`: the three `pending_checks` rows and the Blockers/Concerns bullet.

## Decisions Made
- RESEARCH A1, as the plan recorded it: a Google Doc is parsed with `filename=None`. Every other Drive file passes `item.name`. This narrows D-04 for Docs only. It can be undone by changing one conditional.
- Expected summaries are hand-written constants. The `.docx` summary is the same text that tests/test_cli_sync.py uses, and it agrees with `document.expected.json` (reader `docx`, appended lines 5 and 7, one line with no time).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] ruff ISC004 in the new source-format test**
- **Found during:** Task 1 GREEN verify (`ruff check src/mnv tests`)
- **Issue:** the RED commit split the expected `reader=paragraphs ...` summary over two implicitly joined strings inside a list.
- **Fix:** the summary moved into a local `summary` constant with the same text, and the GREEN commit includes it. The expected output did not change.
- **Files modified:** tests/test_gdrive.py
- **Commit:** f4aa5bd

**2. [Rule 2 - Missing coverage] The non-Doc half of the Drive filename rule was not pinned**
- **Found during:** a check after Task 2
- **Issue:** the plan pins only the Doc half (a Doc titled `Plan.docx`). Passing `filename=None` for every Drive file left all 25 Drive tests green. So the claim "a real `.docx` file is still detected by name" had no test.
- **Fix:** added `test_drive_docx_file_is_detected_by_its_name`. A Drive Word file `notes.docx` holds the bytes of tests/fixtures/formats/document.docx and is read with `reader=docx`. The fix passed against the shipped code. It fails under the `filename=None` mutation.
- **Files modified:** tests/test_gdrive.py
- **Commit:** e4080c2

**3. [Stricter than planned] `test_drive_file_without_utterances_is_an_error_line`**
- The plan asks for membership checks in the second and third syncs. The test also compares the exact output list of the second sync, and it checks that the new key left no cache copy and that `cache_path` did not change. None of these assertions is weaker than the plan.

**Total deviations:** 2 auto-fixed (1 blocking lint fix, 1 missing coverage) plus 1 stricter assertion set. **Impact:** no change to the behaviour or to any planned assertion. There is one more test than planned (26 Drive tests, 1709 in the full suite).

## Issues Encountered
None.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

Phase 37 is complete (3 of 3 plans) and ready for verification. Both `_record` call sites pass a summary. Folder and Drive sync, and `mnv add`, all read files with their reader and print the parse summary.

## Self-Check: PASSED
- All 4 modified files exist. Commits 5e54316, f4aa5bd, a7ccdc6 and e4080c2 are ancestors of HEAD.
- Task 1 acceptance: `summary=summary` 2; `DOC_MIME` 2; `summary is not None` 0; `filename=None` 1; 26 tests collected in tests/test_gdrive.py (at least 25 needed); 21 lines with `parsed` (at least 10 needed); 0 skip or xfail markers.
- Task 2 acceptance: `blocked by #76` 0; `resolved by phase 37 (ticket #93)` 4; `test_add_format_chooses_the_reader` and `test_sync_source_format_chooses_the_reader` each named in STATE.md; `stored as given` 0 in README.md; `speaker-lines` 1 and `` `parsed` `` 1 in README.md.
- tests/test_no_local_paths.py and tests/test_config_docs.py: 11 passed. The phase-37 folder grep for a local user folder found nothing.
- Plan verification: the full suite gave 1709 passed and 4 deselected (at least 1708 needed). `ruff check .` is clean.
- PRC-001 does not apply: no HTML, CSS, JS, template, static file or web module changed.
