---
phase: 37-wire-readers-into-sync-and-add
plan: "01"
subsystem: sources
tags: [cli, upload, readers, parse-report, config-validation]

requires:
  - phase: 35-readers
    provides: "`parse_transcript_bytes`, `format_parse_report`, `READERS`, `EmptyTranscriptError`"
  - phase: 36-sources-and-the-manifest
    provides: "`add_file`, `record_entry`, `format_line`, `SourceError`, `Config.validate_sources`, `--format` stored on the row"
provides:
  - "`mnv.sources.parse_summary(content, *, filename, format) -> str` (SRC-005, SRC-009)"
  - "`mnv.sources.parse_error_reason(exc) -> str`, with a fixed text for `UnicodeDecodeError`"
  - "`mnv.upload.add_file(...) -> list[str]`: the status line, then the `parsed` line"
  - "`mnv add --format` allow-list against `READERS` (usage error, exit 2)"
  - "`Config.validate_sources` refuses a source `format` outside `READERS` (exit 1)"
affects: [37-02, 37-03]

actuals:
  tokens: 5400
  tasks: 3
  commits: 6
plan_head_before: 27c78aad97480ecdc046a9d04091587a6f3633cd
plan_head_after: 0a6a55b6ca5a2a44d1e6d2aaac3f1a8034633b0c

tech-stack:
  added: []
  patterns:
    - "Read the file with its reader before `open_manifest`, so a file that cannot be read creates nothing"
    - "Return output lines separately, so `_print_output` redacts secrets line by line"
    - "Reader names are checked by exact membership in `READERS`: no trimming, no case folding"

key-files:
  created: []
  modified:
    - src/mnv/sources.py
    - src/mnv/upload.py
    - src/mnv/cli.py
    - src/mnv/config.py
    - tests/test_cli_add.py
    - tests/test_cli_sync.py
    - tests/test_sources_config.py

key-decisions:
  - "37-01: mnv add reads the file with the --format reader (else the SRC-005 order) before the manifest opens, and prints a second tab-separated line `parsed <source> <path> <format_parse_report text>`"
  - "37-01: an unknown --format is an argparse usage error (exit 2) whose text lists the readers and does not echo the value"
  - "37-01: a source format outside READERS is a ConfigError in validate_sources, not at load time, so mnv search and mnv serve still start"
  - "37-01: UnicodeDecodeError gets the fixed reason `cannot decode the file as UTF-8 or UTF-16`; other reader errors keep their mnv text"

patterns-established:
  - "Parse helper: `parse_summary` raises ValueError; callers map it with `parse_error_reason` (add: SourceError; 37-02/37-03 sync: error line)"

requirements-completed: [SRC-005, SRC-009, SRC-004]

coverage:
  - id: D1
    description: "mnv add --format chooses the reader and prints the parsed summary line after the status line"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_format_chooses_the_reader"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_stores_format"
        status: pass
    human_judgment: false
  - id: D2
    description: "Without --format, mnv add detects DOCX by name and Whisper by content"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_without_format_detects_the_reader"
        status: pass
    human_judgment: false
  - id: D3
    description: "A file with zero utterances, undecodable bytes, or bytes the named reader cannot read is refused before the manifest opens"
    requirement: SRC-009
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_file_without_utterances_is_refused"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_unreadable_bytes_are_refused"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unknown reader names are rejected: --format with exit 2, a source format with exit 1 before any file is read"
    requirement: SRC-005
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_unknown_format_is_a_usage_error"
        status: pass
      - kind: integration
        ref: "tests/test_sources_config.py#test_config_check_rejects_an_unknown_source_format"
        status: pass
      - kind: integration
        ref: "tests/test_sources_config.py#test_unknown_source_format_override_stops_sync_before_reading"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_source_format_accepts_every_reader_name"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_stores_source_format"
        status: pass
    human_judgment: false
  - id: D5
    description: "SRC-004 upload rules unchanged: source upload, origin add, id weekly-sync, clash id, unchanged/changed on re-add"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_upload_registers_weekly_sync"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_id_clash_with_a_synced_meeting"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_twice_is_unchanged"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-12-14
status: complete
---

# Phase 37 Plan 01: Wire readers into mnv add Summary

**`mnv add` now reads each file with the `--format` reader, or else the SRC-005 order. It prints the SRC-009 parse summary as a second `parsed` line, and refuses empty or unreadable files before anything is written. Unknown reader names fail early: `--format` with exit 2, a source `format` with exit 1.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-14T00:20:37Z
- **Completed:** 2026-12-14T00:30:41Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments
- `add_file` calls `parse_summary` right after the file is read and before `open_manifest`. A reader `ValueError` becomes `SourceError("cannot read <file>: <reason>")`, so nothing is created. On success it returns `[status line, parsed line]`.
- `parse_summary` and `parse_error_reason` in `src/mnv/sources.py` are the shared helpers that plans 37-02 (folder sync) and 37-03 (Drive sync) will call.
- `_parse_format` checks exact membership in `READERS`. `SRT`, ` srt`, `webvtt ` and `""` are all usage errors.
- `Config.validate_sources` refuses a source `format` outside `READERS`. This covers `mnv sync`, `mnv sync --source NAME` and `mnv config check`, and also environment overrides.

## Task Commits

1. **Task 1: End-to-end `mnv add` reads the file with the chosen reader and prints the parse summary** (tracer)
   - RED `6300324` (test), GREEN `27f760c` (feat)
2. **Task 2: Unreadable bytes get one stable reason, and `mnv add` detects the reader by name and by content**
   - RED `0ebff76` (test), GREEN `fe0338b` (feat)
3. **Task 3: Refuse a source `format` that is not a reader name before any file is read**
   - RED `528f5b4` (test), GREEN `0a6a55b` (feat)

## TDD Evidence

- **Task 1 RED:** 12 of 22 tests in tests/test_cli_add.py failed on assertions. Target `test_add_format_chooses_the_reader` printed only the `new` line, with no `parsed` line. The `--format` cases did not raise `SystemExit`, and the empty files were accepted (exit 0). The classifier gave RED_EVIDENCE_OK on the JUnit report. Semantic assessment: every failure was the planned missing behavior; there were no import, collection or fixture errors.
- **Task 2 RED:** only `test_add_unreadable_bytes_are_refused[undecodable]` failed. It printed the codec message `'utf-8' codec can't decode byte 0xe9 ...` instead of the fixed text. The other four cases (docx-on-text, whisper-on-text and both detection cases) already passed after Task 1, as the plan expected. They pin the behavior and need no new code. The classifier gave RED_EVIDENCE_OK.
- **Task 3 RED:** 4 tests failed on the planned assertion: the bad format was accepted with exit 0. The 6 cases of `test_source_format_accepts_every_reader_name` passed already (positive guard). The classifier gave RED_EVIDENCE_OK.
- **GREEN:** after each feat commit, the full suite and `ruff check .` were green (1686, 1691 and then 1700 passed, 4 deselected).
- **Tracer gate (Task 1):** auto mode is off and `<verify>` is automated-only. The verify command was re-run after the commit and passed (8 passed). Expansion went ahead with no checkpoint.

## Files Created/Modified
- `src/mnv/sources.py`: adds the `mnv.ingest` import, `parse_summary` and `parse_error_reason`. `_record`, `_sync_folder`, `_sync_drive` and `record_entry` are unchanged.
- `src/mnv/upload.py`: parse step before the manifest; returns two lines; docstrings cite SRC-005 and SRC-009.
- `src/mnv/cli.py`: `READERS` allow-list in `_parse_format`; `_run_add` prints every returned line; the module docstring cites SRC-005 and SRC-009.
- `src/mnv/config.py`: `READERS` check in `validate_sources` (not in `SOURCE_COMMON_FIELDS`).
- `tests/test_cli_add.py`: 4 exact output lists migrated with the `parsed` line; `test_add_stores_format` rewritten for D-05; 5 new tests (12 cases).
- `tests/test_cli_sync.py`: `test_sync_stores_source_format` rewritten for D-05. The `webvtt` and `srt` runs keep their exact lists. `no-such-reader` now expects the exact config error, and the rows stay unchanged.
- `tests/test_sources_config.py`: 3 new tests (9 cases).

## Decisions Made
The plan settled RESEARCH assumptions A2, A3 and A4, and they were followed as written. Expected summary strings in the tests are written by hand. Only the `reader` value is read from the `*.expected.json` oracle.

## Deviations from Plan

None. The plan was executed exactly as written.

## Issues Encountered
- Ruff `ISC004` flagged implicitly concatenated strings inside list literals in the new tests. They were wrapped in parentheses, or moved to a named variable, before the RED commits.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

Ready for 37-02. Notes for 37-02 and 37-03:
- Call `parse_summary(content, filename=..., format=source.format)` and map its ValueError with `parse_error_reason`.
- `tests/test_cli_add.py::test_add_id_clash_with_a_synced_meeting` keeps its `mnv sync` output list unchanged. 37-02 adds the `parsed` line there when sync starts to read.
- `tests/test_sources_config.py::test_source_path_override_reaches_sync` and `test_data_dir_override_moves_the_manifest` compare exact sync output. They belong to 37-02's Group P migration.

## Self-Check: PASSED
- All 7 modified files exist; commits 6300324, 27f760c, 0ebff76, fe0338b, 528f5b4 and 0a6a55b are ancestors of HEAD.
- Every task's acceptance greps were re-run and pass: `parse_summary(` appears once in sources.py; `READERS` is not in `SOURCE_COMMON_FIELDS`; there are no skip or xfail markers; tests/test_cli_add.py has no reader calls. Collection counts are 27 (test_cli_add.py) and 66 (test_sources_config.py).
- Plan verification: the 6 named test files plus tests/test_no_local_paths.py give 267 passed; `ruff check .` is clean; the full suite gives 1700 passed, 4 deselected.
- PRC-001 does not apply: no HTML, CSS, JS, template, static file or web module changed.
