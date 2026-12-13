---
phase: 36-sources-and-the-manifest
plan: "03"
subsystem: sources
tags: [sqlite, manifest, sync, folder-source, meeting-id, symlinks]

requires:
  - phase: 36-sources-and-the-manifest
    provides: "36-01: `walk_folder`, `accepted`, `record_entry`, `assign_meeting_id`, `meeting_slug`, `clash_hex`, `mnv sync` for folder sources"
provides:
  - "`walk_folder(root, *, exclude=None)`: a folder that resolves to `exclude` prints one `skipped <name>/` line and is not entered"
  - "Folder sync passes the resolved `data_dir`, so a data folder inside a source is never synced into itself"
  - "Tests that pin every SRC-002 and SRC-004 scenario and probe edge through `mnv sync`, plus manifest unit tests"
affects: [36-04, 36-05]

actuals:
  tokens: 4500
  tasks: 2
  commits: 3
plan_head_before: ceb3a4695cc1cb19c8946249d06efcdfaf3d2dba
plan_head_after: 5b316ff75cb82890f88a174254ada2b8dbfcacd8

tech-stack:
  added: []
  patterns:
    - "The data-folder check sits in the `is_dir` branch, after the symlink and dot-name checks, and compares `Path(entry.path).resolve()` with the resolved `data_dir`"
    - "A FIFO test patches `Path.read_bytes` to raise instead of read, so a regression fails loudly instead of hanging"

key-files:
  created:
    - tests/test_manifest.py
  modified:
    - src/mnv/sources.py
    - tests/test_cli_sync.py

key-decisions:
  - "`exclude=data_dir.resolve()` is passed from `_sync_folder`, which already receives `data_dir`, because `sync()` never calls `walk_folder` directly"
  - "Task 2 found no failing test on the 36-01 code, so it has a `test` commit and no `feat` or `fix` commit; no failing test or broken code was made up to create a RED"

patterns-established:
  - "Each output test compares the full ordered stdout line list, so `skipped` lines are checked in their sorted label position"

requirements-completed: [SRC-002, SRC-004, SRC-001]

coverage:
  - id: D1
    description: "SRC-002 Other files: `a.txt` is new; `README.md`, `.DS_Store` and `notes.pdf` are skipped; with `suffixes: [.txt, .md]` `README.md` is new. Skipped files get no row and no cache copy"
    requirement: SRC-002
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_skips_files_that_are_not_accepted"
        status: pass
    human_judgment: false
  - id: D2
    description: "A synced file that stops being accepted prints `skipped`, then `removed`, and its cache copy is deleted"
    requirement: SRC-002
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_no_longer_accepted_file_is_removed"
        status: pass
    human_judgment: false
  - id: D3
    description: "Symlinked files and folders, dot folders and FIFOs are skipped and never read; no byte of a link target reaches the cache"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_skips_symlinks_without_reading_targets"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_skips_dot_folders_and_special_files"
        status: pass
    human_judgment: false
  - id: D4
    description: "A `data_dir` inside a source folder prints one `skipped store/` line on every sync and is never walked"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_skips_the_data_dir_inside_a_source"
        status: pass
    human_judgment: false
  - id: D5
    description: "Suffix edges: `.txt` and `README` are skipped, `a.tar.txt` gets id `a-tar`, the 0-byte `empty.txt` is new with size 0, and matching is case-sensitive (`MEETING.TXT`)"
    requirement: SRC-002
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_suffix_edges"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_suffix_case_is_exact"
        status: pass
    human_judgment: false
  - id: D6
    description: "Meeting id rule and clash: slug cases (including Cyrillic, NFD input and an empty slug), the sha256 clash formula, fallback to 8, then 16, then 64 hex digits against removed rows, and WAL with `user_version` 1 and a UNIQUE `meeting_id`"
    requirement: SRC-004
    verification:
      - kind: unit
        ref: "tests/test_manifest.py#test_meeting_slug_rule"
        status: pass
      - kind: unit
        ref: "tests/test_manifest.py#test_clash_hex_matches_the_spec_formula"
        status: pass
      - kind: unit
        ref: "tests/test_manifest.py#test_assign_meeting_id_falls_back_to_longer_suffixes"
        status: pass
      - kind: unit
        ref: "tests/test_manifest.py#test_empty_slug_gives_meeting_then_a_clash_suffix"
        status: pass
      - kind: unit
        ref: "tests/test_manifest.py#test_manifest_is_wal_with_unique_meeting_ids"
        status: pass
    human_judgment: false
  - id: D7
    description: "Through `mnv sync`: the two-source clash gives `weekly-sync-57ea6b9d`, a folder move gives `weekly-sync-c77a0954` while the removed row keeps `weekly-sync`, a reappearing key keeps its id and first_sync, identical files get two ids, and `Нарада.txt` gives `нарада`"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_id_clash_across_two_sources"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_folder_move_gets_new_key_and_clash_id"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_reappearing_file_keeps_its_id"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_identical_files_get_two_ids"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_unicode_names_keep_letters"
        status: pass
    human_judgment: false
  - id: D8
    description: "A source `format` is stored on each row as written, is NULL when absent, and is refreshed on an `unchanged` row; it is never checked against reader names"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_stores_source_format"
        status: pass
    human_judgment: false
  - id: D9
    description: "Backstops: a file deleted between listing and reading gives one `error` line and is removed on the next sync; two processes never assign the same id (BEGIN IMMEDIATE plus UNIQUE `meeting_id`)"
    verification: []
    human_judgment: true
    rationale: "The plan marks both as backstops with no test. They rest on code review of `_sync_folder`, `record_entry` and the schema. The UNIQUE constraint itself is tested in test_manifest_is_wal_with_unique_meeting_ids"
  - id: D10
    description: "Prohibition: an id once given to one (source, source file id) is never given to another key, even after that key is removed"
    verification:
      - kind: unit
        ref: "tests/test_manifest.py#test_assign_meeting_id_falls_back_to_longer_suffixes"
        status: pass
    human_judgment: true
    rationale: "The plan marks this prohibition `verification: judgment`. Tests show that removed rows block their ids, but the claim covers every write path, including the later `mnv add` and Drive plans"

duration: 7min
completed: 2026-12-13
status: complete
---

# Phase 36 Plan 03: Accepted files and meeting ids Summary

**`mnv sync` now skips a data folder that lies inside a source folder (`walk_folder(exclude=...)`). 20 new tests pin every SRC-002 and SRC-004 scenario: accepted files, links, dot folders, FIFOs, suffix edges, the clash ids `weekly-sync-57ea6b9d` and `weekly-sync-c77a0954`, and the stored source `format`.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-13T15:58:25Z
- **Completed:** 2026-12-13T16:05:17Z
- **Tasks:** 2
- **Files modified:** 3 (1 created, 2 modified)

## Accomplishments

- `walk_folder` has the new keyword `exclude`. A folder that resolves to it gives one `skipped <name>/` line and is not entered. Folder sync passes `data_dir.resolve()`. Before this fix, a `data_dir: src/store` inside source `src` listed the manifest files. On the second sync it would have taken its own cache copies as new transcripts.
- `tests/test_cli_sync.py` gained 13 tests. They run through `mnv sync` and compare the full ordered output. They cover the SRC-002 Other files scenario, a file that stops being accepted, symlinks with secret targets, dot folders, a FIFO, the data folder, suffix edges, exact suffix case, the two-source clash, the folder move, a reappearing key, identical files, Cyrillic names and the source `format`.
- `tests/test_manifest.py` (new, 11 test cases) covers the slug rule, the clash formula, the 8, 16 and 64 hex fallback against removed rows, the empty slug, WAL mode, `user_version` 1 and the UNIQUE `meeting_id`.
- All other signatures from 36-01 are unchanged. Only `walk_folder` gained the keyword `exclude`.

## Task Commits

1. **Task 1: Skip everything that is not an accepted transcript** (tracer)
   - `4016317` test: seven tests. Six passed on the 36-01 code. The data_dir test failed.
   - `e7d6543` feat: the `exclude` keyword and the data folder skip.
2. **Task 2: Stable meeting ids, the clash rule and the source format** (TDD)
   - `5b316ff` test: 18 test cases. All of them passed on the 36-01 code, so no feat or fix commit followed.

## Test Counts (observed)

- Before the plan: `tests/test_cli_sync.py` gave 14 passed.
- Task 1 RED: the selection (`-k "accepted or symlink or dot_folders or data_dir or suffix"`) gave 1 failed and 6 passed.
- Task 1 GREEN: 7 passed. The whole of `tests/test_cli_sync.py` gave 21 passed.
- Task 2: `tests/test_manifest.py tests/test_cli_sync.py` gave 38 passed. `ruff check src/mnv tests` passed.
- Wave gate: `uv run --offline --frozen pytest` gave 1190 passed and 4 deselected (the `model` tests). `uv run --offline --frozen ruff check .` passed.

## TDD Gate Compliance

- **Task 1 (tracer, no tdd flag):** the tests were committed first. The RED evidence came from a pytest JUnit report. The classifier `gsd-tools check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`): 7 tests, 1 failing, exit 1.
  - **Semantic assessment:** the target `test_sync_skips_the_data_dir_inside_a_source` failed on its planned assertion. The output held `skipped` lines for `store/manifest.sqlite`, `-shm` and `-wal` instead of one `skipped store/` line, because the walk entered the data folder. There was no import, collection or fixture fault.
  - The other six tests were already green, because 36-01 already handles symlinks, dot names, special files, suffixes and the removal of keys that are no longer accepted. GREEN `e7d6543` descends from RED `4016317`.
- **Task 2 (tdd="true"):** the classifier returned `INVALID_RED` (`unexpected_green`). Target `test_sync_id_clash_across_two_sources`, 38 tests, exit 0.
  - 36-01 already implements every behaviour this task asks for: the slug rule, the clash fallback, UNIQUE, WAL, id reuse when a key reappears, and the format refresh. The plan says to fix the code "only where a test fails", so there is no GREEN commit for this task.
  - The tests were checked against deliberate, uncommitted code changes. Dropping the format update on the unchanged path failed `test_sync_stores_source_format`. Removing the 16 hex candidate failed `test_assign_meeting_id_falls_back_to_longer_suffixes`. Giving a returning key a new id failed `test_sync_reappearing_file_keeps_its_id` and two older tests. All three changes were reverted.
- **Plan-level gate:** the RED `test(36-03)` commit `4016317` comes before the GREEN `feat(36-03)` commit `e7d6543`.
- **Tracer gate:** the mode is `end-of-phase` and the verify is automated only. The verify was re-run after `e7d6543` and passed (7 passed), so the plan moved on to Task 2 without a checkpoint.

## Files Created/Modified

- `src/mnv/sources.py`: `walk_folder(root, *, exclude=None)`. `_sync_folder` passes `exclude=data_dir.resolve()`.
- `tests/test_cli_sync.py`: 13 new tests plus the helpers `TEAM_CONFIG`, `_cache_files` and `_not_accepted_folder`.
- `tests/test_manifest.py` (new): the five tests named in the plan, plus `test_meeting_slug_input_is_really_decomposed`.

## Decisions Made

- **Where `exclude` is passed:** the plan says `sync` passes it. In the 36-01 code, `sync()` calls `_sync_folder`, which calls `walk_folder` and already receives `config.data_dir`. So the keyword is passed there. The value is the same.
- **No fake RED in Task 2:** see TDD Gate Compliance. Adding a broken test or broken code just to show a RED would have been against the plan's "fix only where a test fails".

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Test strength] Extra assertions beyond the named tests**
- **Found during:** Task 2
- **Issue:** Some planned checks could pass even if the code were wrong:
  - The first_sync check can pass by chance when every write happens in the same second.
  - `webvtt` and `srt` may become real reader names, so they cannot show that the format is never validated.
  - The 64 hex fallback had no end case.
- **Fix:**
  - `test_sync_reappearing_file_keeps_its_id` patches `mnv.sources.now_utc` with a clock that gives a new time on every call.
  - `test_sync_stores_source_format` also stores `no-such-reader`.
  - The fallback test also expects `ManifestError` when all four candidates are taken.
  - `test_meeting_slug_input_is_really_decomposed` proves that the NFD case really feeds a decomposed name.
- **Files modified:** `tests/test_cli_sync.py`, `tests/test_manifest.py`
- **Committed in:** `5b316ff`

---

**Total deviations:** 1 auto-fixed (Rule 2, tests only).
**Impact on plan:** No production scope was added.

## Issues Encountered

None.

## Known Stubs

None.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Plans 36-04 (`mnv add`) and 36-05 (Drive) can rely on `accepted`, `record_entry`, `assign_meeting_id` and `walk_folder` as before. The only change is the keyword `exclude` on `walk_folder`.
- The deferred item from 36-02 still stands: `mnv sync` on a `gdrive` source reaches `_sync_folder` until 36-05 adds the Drive branch.

## Self-Check: PASSED

- FOUND: `src/mnv/sources.py`, `tests/test_cli_sync.py`, `tests/test_manifest.py`
- FOUND commits: `4016317`, `e7d6543`, `5b316ff`. All three are ancestors of HEAD.
- Key-link patterns are present: `exclude=` and `assign_meeting_id` in `src/mnv/sources.py`, and `57ea6b9d` in `tests/test_manifest.py`.
- All acceptance criteria of both tasks were re-run and pass, and so does the wave gate (pytest and ruff).
