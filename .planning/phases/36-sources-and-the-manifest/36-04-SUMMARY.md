---
phase: 36-sources-and-the-manifest
plan: "04"
subsystem: sources
tags: [cli, upload, manifest, sqlite, meeting-id]

requires:
  - phase: 36-sources-and-the-manifest
    provides: "36-01: `accepted`, `record_entry`, `format_line`, `SourceError`, origin-aware removal pass; 36-02: `SOURCE_NAME`, `Config.sources`, `Config.data_dir`; 36-03: meeting id clash rule"
provides:
  - "`mnv add <file> [--source NAME] [--format READER]` (SRC-004 Upload)"
  - "`mnv.upload.add_file(config, path, *, source=UPLOAD_SOURCE, format=None) -> str` and `UPLOAD_SOURCE = \"upload\"`"
  - "Three `pending_checks` rows (`blocked by #76`) and one Blockers/Concerns bullet in STATE.md"
affects: [36-05, ticket-76-readers]

actuals:
  tokens: 3300
  tasks: 3
  commits: 3
plan_head_before: 7a8760a24f74fee907d00cf71ee50ba203f7c053
plan_head_after: 4a606f83af4ae9d063650486a259fb1742a25142

tech-stack:
  added: []
  patterns:
    - "Every refusal check runs before `open_manifest`, so a refused file never creates `.mnv/`"
    - "The modified time comes from the same `os.lstat` result that proved the file is regular"

key-files:
  created:
    - src/mnv/upload.py
    - tests/test_cli_add.py
  modified:
    - src/mnv/cli.py
    - .planning/STATE.md

key-decisions:
  - "36-04: mnv add keys a file by its resolved absolute path and takes its meeting id from the file name; rows get origin add, so no sync removes them"
  - "36-04: a missing file gives the same one-line `<path>: not a regular file` refusal as a directory or a symlink"
  - "36-04: Task 2 found no failing test on the Task 1 code, so it has a test commit and no feat commit; the tests were checked against seven deliberate breakages instead"

patterns-established:
  - "Refusal tests assert exit 1, one `mnv: error: ` stderr line, empty stdout, no manifest row and no `.mnv` folder"

requirements-completed: [SRC-004, SRC-002]

coverage:
  - id: D1
    description: "`mnv add 'notes/Weekly Sync.txt'` prints one `new` line and stores a row with source `upload`, the resolved path as key, origin `add` and meeting id `weekly-sync`; the cache holds the same bytes"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_upload_registers_weekly_sync"
        status: pass
    human_judgment: false
  - id: D2
    description: "A source name configured in `sources`, or an invalid one, is refused with one error line and exit 1; another valid name such as `inbox` works"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_refuses_configured_source"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_refuses_invalid_source_name"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_other_source_name"
        status: pass
    human_judgment: false
  - id: D3
    description: "Unaccepted suffixes, dot names, a missing file, a directory and a symlink are refused with one error line and exit 1, before any byte is read or `.mnv/` is created"
    requirement: SRC-002
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_refuses_unaccepted_or_dot_file"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_refuses_missing_file_directory_and_symlink"
        status: pass
    human_judgment: false
  - id: D4
    description: "`--format` is stored as given (`srt`, `anything-at-all`), NULL without it; a blank value is a usage error (exit 2)"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_stores_format"
        status: pass
    human_judgment: false
  - id: D5
    description: "Adding the same file twice gives `unchanged` with one row; changed bytes give `changed` with the same id; a clash with a synced `weekly-sync` gives the sha256 suffix id"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_twice_is_unchanged"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_id_clash_with_a_synced_meeting"
        status: pass
    human_judgment: false
  - id: D6
    description: "Added rows survive a sync of a later-configured source with the same name; the input file keeps its bytes and mtime"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_add.py#test_added_rows_survive_a_sync_of_a_same_named_source"
        status: pass
      - kind: integration
        ref: "tests/test_cli_add.py#test_add_never_writes_the_input_file"
        status: pass
    human_judgment: false
  - id: D7
    description: "STATE.md lists the three checks that wait for ticket #76 as `pending_checks` rows with status `blocked by #76`; no skipped or xfail test stands in for them"
    verification:
      - kind: other
        ref: "grep -c 'blocked by #76' .planning/STATE.md (3); grep -c pending_checks .planning/STATE.md (4)"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-12-13
status: complete
---

# Phase 36 Plan 04: mnv add Summary

**`mnv add <file> [--source NAME] [--format READER]` registers one transcript through the same accepted rule, cache, manifest and id rule as a folder sync. It keys the file by its resolved path, takes the id from the file name (`weekly-sync`) and stores `--format` as given. The three checks that wait for the #76 readers are tracked in STATE.md.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-13T16:09:04Z
- **Completed:** 2026-12-13T16:16:46Z
- **Tasks:** 3
- **Files modified:** 4 (2 created, 2 modified)

## Accomplishments

- `src/mnv/upload.py` (new) has `UPLOAD_SOURCE = "upload"` and `add_file`. It runs five checks in the planned order, all before the manifest opens:
  1. The source name must match `SOURCE_NAME`.
  2. The source name must not be configured in `sources`.
  3. The path must be a regular file, not a symlink (`os.lstat` and `S_ISREG`).
  4. The file name must pass the accepted rule.
  5. The bytes must be readable.
- It then calls `record_entry` with `origin="add"`. Each refusal is a `SourceError`, so `main` prints one `mnv: error:` line and exits 1.
- `src/mnv/cli.py` has the `add` subcommand, `_parse_format` (a blank value is a usage error) and `_run_add`.
- `tests/test_cli_add.py` (new) holds the tracer test and the ten Task 2 tests, 14 test cases in all.
- STATE.md has three `pending_checks` rows (`blocked by #76`) and one Blockers/Concerns bullet.

## Task Commits

1. **Task 1: Register one uploaded file end to end with mnv add** (tracer): `555b261` (feat). The test was written first. It failed because argparse rejected the unknown `add` command.
2. **Task 2: Refusals, `--format` and sync safety** (TDD): `9d170bc` (test). There is no feat commit; see TDD Gate Compliance.
3. **Task 3: Record the checks that wait for ticket #76 in STATE.md**: `4a606f8` (docs).

## Test Counts (observed)

- Task 1: `pytest tests/test_cli_add.py -k upload` gave 1 passed. `tests/test_cli_sync.py tests/test_cli_config.py` gave 118 passed. The full suite gave 1191 passed.
- Task 2: `tests/test_cli_add.py tests/test_cli_sync.py` gave 41 passed. `ruff check src/mnv tests` passed.
- Task 3: `grep -c "blocked by #76"` printed 3, and `grep -c "pending_checks"` printed 4. `tests/test_no_local_paths.py` passed.
- Wave gate: `uv run --offline --frozen pytest` gave 1204 passed and 4 deselected (the `model` tests). `uv run --offline --frozen ruff check .` passed.

## TDD Gate Compliance

- **Task 1 (tracer, no tdd flag):** the test was written first and failed with `SystemExit` from argparse (`invalid choice: 'add'`). That is not an assertion failure, so it is not a classifier-valid RED. As in 36-01, the tracer task is one feat commit.
- **Tracer gate:** the mode is `end-of-phase` and the verify is automated only. The verify was re-run after `555b261` and passed (1 passed), so the plan moved on to Task 2 without a checkpoint.
- **Task 2 (tdd="true"):** the classifier `gsd-tools check tdd-red-evidence` read a pytest JUnit report. It returned `INVALID_RED` (`unexpected_green`): target `test_add_refuses_configured_source`, 14 tests, 14 passing, exit 0.
  - **Why:** Task 1's action already specifies all five checks, `_parse_format`, `origin="add"` and the resolved-path key. The 36-01 removal pass already reads only origin `sync` rows. So every Task 2 behaviour existed before its tests did. Task 1 was not cut back, and no failure was made up to force a RED.
  - **Proof that the tests bite:** each of these deliberate, uncommitted changes made tests fail. All were reverted with `git checkout -- <file>`.

    | Change | Failing tests |
    |---|---|
    | No configured-source check | `test_add_refuses_configured_source` |
    | `origin="sync"` | `test_add_upload_registers_weekly_sync`, `test_add_other_source_name`, `test_added_rows_survive_a_sync_of_a_same_named_source` |
    | No `S_ISREG` check | `test_add_refuses_missing_file_directory_and_symlink` |
    | Key not resolved | four tests, among them `test_add_twice_is_unchanged` and `test_add_id_clash_with_a_synced_meeting` |
    | Empty `--format` accepted | `test_add_stores_format` |
    | `format` not passed on | `test_add_stores_format` |
    | Modified time from the clock | `test_add_never_writes_the_input_file` |

- **Origin protection:** it works as 36-01 built it. No 36-01 defect was found, and `sources.py` was not edited.

## Files Created/Modified

- `src/mnv/upload.py` (new): `UPLOAD_SOURCE` and `add_file`.
- `src/mnv/cli.py`: the `add` subcommand, `_parse_format`, `_run_add`, and the module docstring mentions `mnv add` (SRC-004).
- `tests/test_cli_add.py` (new): 11 named tests (14 cases with the parametrized names).
- `.planning/STATE.md`: three `pending_checks` rows and one Blockers/Concerns bullet.

## Decisions Made

- **Message for a missing file:** `os.lstat` raises on a missing path. That case gets the planned `<path>: not a regular file` message, so missing files, directories and symlinks share one refusal.
- **Modified time:** it comes from the same `lstat` result that proved the file is regular. The private `_modified_time` in `sources.py` is not imported.
- **Name in messages:** messages show the path as given, passed through `strip_control_chars`. `--source` values are shown only after the `SOURCE_NAME` check, except in the `invalid source name` message, which also strips control characters.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Test strength] Extra assertions beyond the named behaviours**
- **Found during:** Task 2
- **Issue:** Some planned checks could pass even if the code were wrong.
- **Fix:**
  - Refusal tests also assert that no `.mnv` folder exists, which proves that the checks run before the manifest opens.
  - `test_add_refuses_invalid_source_name` also tries `../up` and an empty name (threat T-36-12).
  - The symlink case points at a real accepted `.txt` file, so only the link check can refuse it.
  - `test_add_never_writes_the_input_file` sets a fixed old mtime first, so a touch would show. It also checks that the stored `modified_time` is that mtime.
- **Files modified:** `tests/test_cli_add.py`
- **Committed in:** `9d170bc`

---

**Total deviations:** 1 auto-fixed (Rule 2, tests only).
**Impact on plan:** No production scope was added.

## Issues Encountered

None.

## Known Stubs

None. `format` is stored and not yet sent to a reader. That is intended: the readers come with ticket #76, and the three checks that need them are tracked in STATE.md as `blocked by #76`.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Plan 36-05 (Drive) can go ahead. This plan did not touch `sources.py`, `gdrive.py`, `pyproject.toml`, `uv.lock` or `README.md`.
- The deferred item from 36-02 still stands: until 36-05 lands, `mnv sync` on a `gdrive` source reaches `_sync_folder`.
- The ticket #76 work that wires readers into `mnv sync` and `mnv add` must add the tests for the three `pending_checks` rows.

## Self-Check: PASSED

- FOUND: `src/mnv/upload.py`, `src/mnv/cli.py`, `tests/test_cli_add.py`, `.planning/STATE.md`
- FOUND commits: `555b261`, `9d170bc` and `4a606f8`, all ancestors of HEAD.
- Key links: `add_file(` in `src/mnv/cli.py`; `record_entry(` and `SOURCE_NAME` in `src/mnv/upload.py`.
- `tests/test_cli_add.py` has no skip or xfail marks.
- Every acceptance criterion and the wave gate (pytest and ruff) were re-run and pass.
