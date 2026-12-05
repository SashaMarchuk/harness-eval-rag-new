---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
plan: 03
subsystem: index
tags: [bm25, cli, errors, atomic-save, console-script, pyproject]
status: complete

requires:
  - phase: 08-01
    provides: "src/mnv/index.py (IndexBuildError, collect_transcripts, build_index, save_index, index_folder) and src/mnv/cli.py main(argv), which already maps IndexBuildError to exit 1"
  - phase: 08-02
    provides: "13 index tests (statistics, tokenizer, file selection, determinism) that must stay green unchanged"
provides:
  - "src/mnv/index.py: index_folder raises IndexBuildError for a missing folder, a non-folder, no transcripts, a duplicate meeting id, an unreadable file and no utterances, all before any write; save_index turns OSError into IndexBuildError and removes its temp file"
  - "tests/test_cli_index.py: 9 error-path tests through main(argv)"
  - "tests/test_index.py: test_save_is_atomic"
  - "pyproject.toml: [project.scripts] mnv = \"mnv.cli:main\" (human-gated path)"
  - "tests/test_console_script.py: 3 tests for the installed mnv script"
affects: [SRCH-001]

actuals:
  tokens: 2064
  tasks: 2
  commits: 3
plan_head_before: d28d60ff7e86f2ab053024571424707ffdccdc01
plan_head_after: 1489a8b33ab23d5965a9b16964f6ebf4605d9efe

tech-stack:
  added: []
  patterns:
    - "Validate everything, then write: every expected failure raises IndexBuildError before save_index runs"
    - "Narrow exception handling only: (OSError, UnicodeDecodeError) on read, OSError on save; no catch-all, so real bugs keep their traceback"
    - "Console-script tests run the venv script next to sys.executable with cwd=tmp_path"

key-files:
  created:
    - tests/test_console_script.py
  modified:
    - src/mnv/index.py
    - tests/test_cli_index.py
    - tests/test_index.py
    - pyproject.toml

key-decisions:
  - "Error behaviour (Claude's discretion, from the plan objective): exit 1 with 'mnv: error: <message>' for a missing folder, a non-folder argument, no .txt/.vtt files, no utterances in any transcript, two files with the same meeting id, an unreadable or non-UTF-8 file, and a failed save; argparse keeps exit 2 for usage errors"
  - "A single transcript with zero chunks among others stays allowed (listed with chunks: 0); only a build with zero chunks in total is an error"
  - "src/mnv/cli.py needed no change: it already catches only IndexBuildError"

patterns-established:
  - "Error messages name files and folders plus the OS or decoder reason, never transcript text"

requirements-completed: [IDX-001]

coverage:
  - id: D1
    description: "Missing folder or a folder argument that is a regular file: exit 1, stderr starts with 'mnv: error:', stdout empty, no index/ folder"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_missing_folder_is_a_clear_error"
        status: pass
      - kind: integration
        ref: "tests/test_cli_index.py#test_folder_argument_that_is_a_file_is_a_clear_error"
        status: pass
    human_judgment: false
  - id: D2
    description: "No .txt/.vtt files, or no utterances at all: exit 1 with a clear message, nothing written"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_empty_folder_is_a_clear_error"
        status: pass
      - kind: integration
        ref: "tests/test_cli_index.py#test_no_utterances_is_a_clear_error"
        status: pass
    human_judgment: false
  - id: D3
    description: "a.txt and a.vtt share meeting id a: exit 1, the message names both files, nothing written"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_duplicate_meeting_id_is_an_error"
        status: pass
    human_judgment: false
  - id: D4
    description: "Invalid UTF-8 transcript: exit 1, message names bad.txt, holds no transcript text and no traceback, nothing written"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_unreadable_file_is_a_clear_error"
        status: pass
    human_judgment: false
  - id: D5
    description: "No subcommand: argparse usage error, exit 2, 'usage: mnv' on stderr (in process and through the console script)"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_missing_subcommand_is_a_usage_error"
        status: pass
      - kind: e2e
        ref: "tests/test_console_script.py#test_console_script_usage_error_exits_2"
        status: pass
    human_judgment: false
  - id: D6
    description: "Check 4, failure side: a failed build keeps the existing index/index.json; a failed swap keeps the old bytes and leaves no temp file; an index path taken by a regular file is a clear error and the file is untouched"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_failed_build_keeps_existing_index"
        status: pass
      - kind: unit
        ref: "tests/test_index.py#test_save_is_atomic"
        status: pass
      - kind: integration
        ref: "tests/test_cli_index.py#test_index_path_blocked_by_a_file_is_a_clear_error"
        status: pass
    human_judgment: false
  - id: D7
    description: "Check 1 through the real console command: the installed mnv script runs 'mnv index data' in a copy of data/, exits 0, prints meetings: 3, chunks: 4, saved: index/index.json"
    requirement: IDX-001
    verification:
      - kind: e2e
        ref: "tests/test_console_script.py#test_console_script_indexes_sample_data"
        status: pass
    human_judgment: false
  - id: D8
    description: "D-09: pyproject.toml declares [project.scripts] mnv = 'mnv.cli:main'; dependencies stay []; uv.lock and openspec/ unchanged since e077d5a"
    requirement: IDX-001
    verification:
      - kind: unit
        ref: "tests/test_console_script.py#test_entry_point_declared"
        status: pass
      - kind: other
        ref: "git diff --quiet e077d5a -- uv.lock openspec/ (exit 0); git diff --numstat e077d5a -- pyproject.toml (3 added, 0 removed)"
        status: pass
    human_judgment: true
    rationale: "pyproject.toml is on the harness always_human_paths list, so a person must review the three-line diff before merge"

duration: 2min (2026-12-05T22:55:53Z to 22:57:44Z, last task commit)
completed: 2026-12-05
---

# Phase 8 Plan 03: Clear index errors and the mnv console command Summary

**Every expected failure of `mnv index` now ends with exit 1 and one `mnv: error:` line before anything is written, so an existing index is never damaged. The installed `mnv` console command runs `mnv index data` end to end.**

## Performance

- **Duration:** about 2 min
- **Started:** 2026-12-05T22:55:53Z
- **Completed:** 2026-12-05T22:57:44Z
- **Tasks:** 2 of 2
- **Files:** 1 created, 4 modified

## Accomplishments

- `index_folder` checks, in order: the folder exists and is a folder; it holds at least one `.txt` or `.vtt` file; no two files share a meeting id; every file reads as UTF-8; the build has at least one chunk. Only then does it save.
- `save_index` turns any `OSError` (mkdir, temp write, swap) into `IndexBuildError` and removes its temp file as best effort.
- No catch-all handler exists in `index.py` or `cli.py`, so real bugs still show a traceback.
- `pyproject.toml` gained the `[project.scripts]` table; `uv run` installed `.venv/bin/mnv`.
- Full suite: 106 tests pass (93 before this plan, plus 10 in Task 1 and 3 in Task 2).

## Task Commits

1. **Task 1 (RED): failing tests for clear errors and a safe overwrite** - `aef05e1` (test). 9 of 10 failed; `test_missing_subcommand_is_a_usage_error` passed at once, because argparse already exits 2.
2. **Task 1 (GREEN): clear errors before any write** - `e7f95fe` (feat)
3. **Task 2: mnv console command (D-09)** - `1489a8b` (feat)

## Files Created/Modified

- `src/mnv/index.py` - validation in `index_folder`; `OSError` handling and temp cleanup in `save_index`
- `tests/test_cli_index.py` - 9 error-path tests, helpers `enter_work` and `make_folder`
- `tests/test_index.py` - `test_save_is_atomic`
- `pyproject.toml` - `[project.scripts]` entry (human-gated)
- `tests/test_console_script.py` - entry point, `mnv index data`, usage error

## pyproject.toml diff for the human reviewer

```diff
@@ -5,6 +5,9 @@ description = "Local search over meeting transcripts"
 requires-python = ">=3.11"
 dependencies = []
 
+[project.scripts]
+mnv = "mnv.cli:main"
+
 [dependency-groups]
 dev = ["pytest>=8", "ruff>=0.6"]
```

`uv.lock` is unchanged. To undo, remove these three lines; nothing else in the phase depends on the script.

## Error messages (discretion choices)

| Input | Exit | Message after `mnv: error: ` |
|-------|------|------------------------------|
| Missing folder or a regular file | 1 | `not a folder: <folder>` |
| No `.txt` or `.vtt` file | 1 | `no .txt or .vtt transcripts in <folder>` |
| Same meeting id twice | 1 | `two transcripts have the meeting id a: a.txt and a.vtt` |
| Unreadable or invalid UTF-8 | 1 | `cannot read bad.txt: 'utf-8' codec can't decode byte 0xff in position 19: invalid start byte` |
| No utterances in any transcript | 1 | `no utterances found in the transcripts in <folder>` |
| Save fails (for example `index` is a file) | 1 | `cannot save the index in index: <OS reason>` |
| No subcommand | 2 | argparse usage text |

## Ticket checks 1 to 6: test mapping for the whole phase

| Check | What it proves | Tests |
|-------|----------------|-------|
| 1 | `mnv index data` saves the index and reports meetings and chunks | `tests/test_cli_index.py#test_index_sample_data` (08-01); `tests/test_console_script.py#test_console_script_indexes_sample_data` (08-03, real console script) |
| 2 | Every top-level `.txt`/`.vtt` file is a meeting | `tests/test_cli_index.py#test_index_sample_data`; `tests/test_index.py#test_every_transcript_represented`, `#test_only_top_level_lowercase_suffixes` (08-02) |
| 3 | Two builds are byte-identical (also across folder spellings and hash seeds) | `tests/test_cli_index.py#test_two_builds_are_byte_identical`, `#test_builds_are_hashseed_independent` (08-02) |
| 4 | A rebuild over an existing index is safe | Success side: `tests/test_cli_index.py#test_rebuild_over_existing_equals_fresh` (08-02). Failure side: `#test_failed_build_keeps_existing_index`, `#test_index_path_blocked_by_a_file_is_a_clear_error`, `tests/test_index.py#test_save_is_atomic` (08-03) |
| 5 | Listing order does not change the output | `tests/test_cli_index.py#test_listing_order_does_not_change_output`; `tests/test_index.py#test_files_are_ordered_by_name` (08-02) |
| 6 | BM25 statistics match a hand computation | `tests/test_index.py#test_statistics_match_hand_computation`, `#test_tokenizer_lowercases_and_splits_on_non_alphanumerics`, `#test_params_record_bm25_settings` (08-02) |

## Decisions Made

- The discretion choices in the plan objective were applied unchanged (see the table above).
- In `test_missing_subcommand_is_a_usage_error` I used `pytest.raises(SystemExit)` to check exit code 2. The behaviour is the one the plan specifies.

## Deviations from Plan

None. The plan was executed exactly as written. `src/mnv/cli.py`, `uv.lock`, `openspec/`, `ingest.py` and `chunking.py` were not touched.

## Issues Encountered

None.

## Gates

- `uv sync`: ok
- `uv run pytest`: 106 passed
- `uv run ruff check .`: All checks passed!
- `test ! -e index`: ok (no `index` at the repository root)
- `git diff --quiet e077d5a -- uv.lock openspec/`: exit 0
- `grep -c "raise IndexBuildError(" src/mnv/index.py`: 6
- No `except Exception`, `except BaseException` or bare `except:` in `index.py` or `cli.py`; no skip or xfail markers in the new tests

## Next Phase Readiness

- IDX-001 is complete for ticket #5. A person must still review the `pyproject.toml` diff (human-gated path).
- SRCH-001 can load `index/index.json` (format version 1).

## Self-Check: PASSED
