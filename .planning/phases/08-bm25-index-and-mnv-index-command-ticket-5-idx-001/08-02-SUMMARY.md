---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
plan: 02
subsystem: testing
tags: [bm25, index, determinism, sha256, pytest]
status: complete

requires:
  - phase: 08-01
    provides: "src/mnv/index.py (tokenize, collect_transcripts, build_index, serialize, save_index, index_folder) and src/mnv/cli.py main(argv)"
provides:
  - "tests/test_index.py: 8 unit tests for the tokenizer, BM25 statistics, saved params, chunk rows, serialization, file selection and name order"
  - "tests/test_cli_index.py: sha256_of helper and 4 determinism tests through main(argv)"
affects: [08-03, SRCH-001]

actuals:
  tokens: 2685
  tasks: 2
  commits: 2
plan_head_before: 05c43f09b93cfe9d0a72da18bbf33254bb7e4e0c
plan_head_after: 00680755f4411b8a448bd2e29ad7b573b3db154f

tech-stack:
  added: []
  patterns:
    - "Byte-level determinism checks: SHA-256 or raw bytes of index/index.json, never parsed JSON"
    - "Listing-order test patches Path.iterdir only for DATA_DIR and records calls, so it cannot pass vacuously"
    - "Hash-seed test runs main in a fresh interpreter (sys.executable -c) with PYTHONHASHSEED 1 and 2"

key-files:
  created:
    - tests/test_index.py
  modified:
    - tests/test_cli_index.py

key-decisions:
  - "No change to src/mnv/index.py: every hand-computed expected value held on the first run"

patterns-established:
  - "Every test that calls main first runs monkeypatch.chdir into tmp_path; the subprocess test uses cwd="

requirements-completed: [IDX-001]

coverage:
  - id: D1
    description: "Check 6: hand-computed BM25 statistics on the fixture (counts, lengths [3, 4, 5], total 12, average 4.0, document frequencies, term frequencies)"
    requirement: IDX-001
    verification:
      - kind: unit
        ref: "tests/test_index.py#test_statistics_match_hand_computation"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-08: tokenizer lowercases and splits on non-alphanumerics (underscore, hyphen, percent); Cyrillic stays whole; params k1 1.5, b 0.75, tokenizer lower-unicode-alnum-v1, version 1"
    requirement: IDX-001
    verification:
      - kind: unit
        ref: "tests/test_index.py#test_tokenizer_lowercases_and_splits_on_non_alphanumerics"
        status: pass
      - kind: unit
        ref: "tests/test_index.py#test_params_record_bm25_settings"
        status: pass
    human_judgment: false
  - id: D3
    description: "Chunk rows carry exactly length, meeting_id, speakers, start_seconds, text; D-07 format is one compact sorted-key UTF-8 line"
    requirement: IDX-001
    verification:
      - kind: unit
        ref: "tests/test_index.py#test_chunk_rows_carry_citation_fields"
        status: pass
      - kind: unit
        ref: "tests/test_index.py#test_serialize_is_compact_sorted_utf8"
        status: pass
    human_judgment: false
  - id: D4
    description: "Check 2 and D-02: every top-level .txt/.vtt is a meeting (zero-chunk transcript listed with chunks 0); subfolders, upper-case suffixes, other suffixes and directories are left out"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_index.py#test_every_transcript_represented"
        status: pass
      - kind: integration
        ref: "tests/test_index.py#test_only_top_level_lowercase_suffixes"
        status: pass
    human_judgment: false
  - id: D5
    description: "Check 3: two builds, an absolute folder path and two processes with PYTHONHASHSEED 1 and 2 give the same SHA-256"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_two_builds_are_byte_identical"
        status: pass
      - kind: integration
        ref: "tests/test_cli_index.py#test_builds_are_hashseed_independent"
        status: pass
    human_judgment: false
  - id: D6
    description: "Check 4: a rebuild over another corpus equals a fresh build, and index/ then holds only index.json"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_rebuild_over_existing_equals_fresh"
        status: pass
    human_judgment: false
  - id: D7
    description: "Check 5 and D-03: reversed and rotated listings give the baseline bytes; files are ordered by file name, not by stem"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_listing_order_does_not_change_output"
        status: pass
      - kind: integration
        ref: "tests/test_index.py#test_files_are_ordered_by_name"
        status: pass
    human_judgment: false

duration: 3min (2026-12-05T22:50Z Step 0 fast-forward to 22:52:28Z Task 2 commit)
completed: 2026-12-05
---

# Phase 8 Plan 02: BM25 statistics and determinism proofs Summary

**Thirteen tests now pin the IDX-001 index: hand-computed BM25 statistics, the Unicode tokenizer, file selection, and byte-identical output across runs, hash seeds, folder spellings, rebuilds and listing orders. `src/mnv/index.py` needed no fix.**

## Performance

- **Duration:** about 3 min
- **Tasks:** 2 of 2
- **Files:** 1 created (`tests/test_index.py`), 1 modified (`tests/test_cli_index.py`)

## Check-to-test map (ticket #5, checks 2 to 6)

| Check | Test |
|-------|------|
| 2 (every transcript represented; D-02 top level only) | `tests/test_index.py::test_every_transcript_represented`, `tests/test_index.py::test_only_top_level_lowercase_suffixes` |
| 3 (same bytes on rebuild) | `tests/test_cli_index.py::test_two_builds_are_byte_identical`, `tests/test_cli_index.py::test_builds_are_hashseed_independent` |
| 4 (rebuild over existing equals fresh) | `tests/test_cli_index.py::test_rebuild_over_existing_equals_fresh` |
| 5 (listing order does not matter; D-03) | `tests/test_cli_index.py::test_listing_order_does_not_change_output`, `tests/test_index.py::test_files_are_ordered_by_name` |
| 6 (hand-computed statistics; D-08) | `tests/test_index.py::test_statistics_match_hand_computation`, `tests/test_index.py::test_tokenizer_lowercases_and_splits_on_non_alphanumerics`, `tests/test_index.py::test_params_record_bm25_settings` |

Also pinned: `test_chunk_rows_carry_citation_fields` (chunk row keys and values) and `test_serialize_is_compact_sorted_utf8` (D-07 format).

## Task Commits

1. **Task 1: statistics, tokenizer, chunk rows, file selection** - `66ba1e3` (test)
2. **Task 2: byte-identical rebuilds, hash seeds, rebuild over existing, listing order** - `0068075` (test)

## Fixes to src/mnv/index.py

None. Every expected value in the plan held on the first run. No expected value was changed.

## TDD note

There was no RED phase. This plan pins behaviour that Plan 08-01 already built, so the tests passed on their first run by design. To show the order tests are not vacuous, the executor removed the `sorted(...)` call in `collect_transcripts` once, without committing. Four tests failed: `test_index_sample_data`, `test_listing_order_does_not_change_output`, `test_every_transcript_represented` and `test_files_are_ordered_by_name`. The file was then restored with `git checkout -- src/mnv/index.py`.

## Verification

- `uv run pytest tests/test_index.py`: 7 passed (after Task 1)
- `uv run pytest tests/test_cli_index.py tests/test_index.py -k "byte_identical or hashseed or rebuild or listing_order or ordered_by_name"`: 5 passed, 8 deselected
- `uv run pytest tests/test_index.py tests/test_cli_index.py`: 13 passed
- `uv run pytest`: 93 passed
- `uv run ruff check .`: All checks passed!
- `test ! -e index` at the worktree root: succeeds
- `git diff --quiet e077d5a -- openspec/ pyproject.toml uv.lock`: exit 0
- No skip or xfail markers in either test file (grep count 0)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Ruff UP012 on `"Привіт".encode("utf-8")`**
- **Found during:** Task 1
- **Issue:** The project's ruff rules flag the explicit `"utf-8"` argument to `str.encode` as unnecessary.
- **Fix:** Wrote `"Привіт".encode()`, with a comment that the default is UTF-8. The assertion checks the same bytes.
- **Files modified:** tests/test_index.py
- **Commit:** 66ba1e3

Environment note: the worktree was created at `c4c2077`, an ancestor of `05c43f0`. As authorized, the executor ran `git merge --ff-only 05c43f0` once (a pure fast-forward) before any work.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: tests/test_index.py, tests/test_cli_index.py
- FOUND: commits 66ba1e3 and 0068075 are ancestors of HEAD
