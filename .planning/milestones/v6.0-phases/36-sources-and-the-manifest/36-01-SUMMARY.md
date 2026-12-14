---
phase: 36-sources-and-the-manifest
plan: "01"
subsystem: sources
tags: [sqlite, wal, manifest, sync, folder-source, cli]

requires:
  - phase: 34-command-provider-classify-and-judge
    provides: strict config loader with redacted diagnostics (src/mnv/config.py)
provides:
  - "`mnv sync [--source NAME]` for folder sources"
  - "SQLite manifest `<data_dir>/manifest.sqlite` in WAL mode (table `files`)"
  - "cache layout `<data_dir>/cache/<source>/<16 hex><suffix>` with atomic writes"
  - "meeting id rule, clash suffix and `assign_meeting_id` (used by 36-03, 36-04, 36-05)"
  - "top-level `data_dir` and `sources` (type `folder`) config keys"
affects: [36-02, 36-03, 36-04, 36-05]

actuals:
  tokens: 10012
  tasks: 2
  commits: 3
plan_head_before: 5be8b7e4823877668f172af5d6078eb79b4cabd4
plan_head_after: 117965d9828ac50ea2aff0b1e9cf95dacd35d2c1

tech-stack:
  added: []
  patterns:
    - "One BEGIN IMMEDIATE transaction per file; the new cache file is written before COMMIT, the stale one deleted after it"
    - "Removal pass only after a complete listing; errored keys count as present"
    - "Output line: <status>\\t<source>\\t<label>[\\t<meeting id or reason>], every field through strip_control_chars"

key-files:
  created:
    - src/mnv/manifest.py
    - src/mnv/sources.py
    - tests/test_cli_sync.py
  modified:
    - src/mnv/config.py
    - src/mnv/cli.py

key-decisions:
  - "An unreadable file whose row is already `removed` stays `removed`, so every row that is not removed has a cache copy"
  - "On a rolled-back record_entry, a newly written cache file that no committed row points at is deleted again"
  - "Task 1 (tracer, no tdd flag) is one feat commit; Task 2 follows RED then GREEN with classifier-checked RED evidence"

patterns-established:
  - "Folder walk: os.scandir recursion, is_symlink() first, dot entries and symlinks are `skipped`, labels sorted as full POSIX paths"
  - "Source-level failures go to stderr as `mnv: error: source <name>: <reason>`; file lines go to stdout"

requirements-completed: [SRC-003, SRC-001, SRC-002]

coverage:
  - id: D1
    description: "Syncing a folder source twice prints two `new`, then two `unchanged` lines; two WAL manifest rows with every SRC-003 column; byte-identical cache copies"
    requirement: SRC-003
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_twice_reports_new_then_unchanged"
        status: pass
    human_judgment: false
  - id: D2
    description: "Changed and removed files give `changed` and `removed` lines; the removed row keeps its id and its cache copy is deleted; same-size, same-mtime edits are detected"
    requirement: SRC-003
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_reports_changed_and_removed"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_detects_a_same_size_change"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_removes_every_file_of_an_emptied_folder"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_lists_removed_lines_last"
        status: pass
    human_judgment: false
  - id: D3
    description: "One unreadable file gives an `error` line and exit 1 while the others are cached; an existing row keeps its id, hash and cache copy"
    requirement: SRC-003
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_unreadable_file_is_an_error_line"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_error_keeps_the_existing_row"
        status: pass
    human_judgment: false
  - id: D4
    description: "A missing root or an unreadable subfolder reports one stderr line, exits 1 and removes nothing"
    requirement: SRC-003
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_missing_root_removes_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_unreadable_subfolder_removes_nothing"
        status: pass
    human_judgment: false
  - id: D5
    description: "Source selection and ordering: name order, `--source NAME`, unknown source and no sources are one error line with exit 1; an empty folder prints nothing"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_source_option_selects_one_source"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_without_sources_is_an_error"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_empty_folder_prints_nothing"
        status: pass
    human_judgment: false
  - id: D6
    description: "Control characters in names print as spaces on one line while the manifest keeps the raw name; the source folder is never written"
    requirement: SRC-002
    verification:
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_control_characters_in_names"
        status: pass
      - kind: integration
        ref: "tests/test_cli_sync.py#test_sync_never_writes_to_the_source_folder"
        status: pass
    human_judgment: false
  - id: D7
    description: "Backstops: concurrent syncs serialize on BEGIN IMMEDIATE with a 30 s busy timeout; an interrupted sync leaves committed rows consistent with their cache copies"
    verification: []
    human_judgment: true
    rationale: "The plan marks both as backstops with no test; they rest on code review of record_entry and open_manifest"

duration: 11min
completed: 2026-12-13
status: complete
---

# Phase 36 Plan 01: Sources and the manifest tracer Summary

**`mnv sync` copies a folder source into `.mnv/cache/<source>/`, records each file in a WAL-mode SQLite manifest and prints one tab-separated status line per file (`new`, `unchanged`, `changed`, `removed`, `skipped`, `error`).**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-13T15:21:32Z
- **Completed:** 2026-12-13T15:32:41Z
- **Tasks:** 2
- **Files modified:** 5 (3 created, 2 modified)

## Accomplishments

- Config accepts top-level `data_dir` (default `.mnv`) and `sources` with type `folder`, `path`, `format` and `suffixes`. Source names must match `[a-z0-9]+(?:[-_][a-z0-9]+)*`, because each name becomes a folder under `cache/`.
- `src/mnv/manifest.py` holds the `files` table (14 columns, primary key on source and source file id, unique meeting id) in WAL mode. It also holds the SRC-004 id rule (`Weekly Sync.txt` gives `weekly-sync`) and the 8, 16 and 64 hex clash suffixes.
- `src/mnv/sources.py` walks folders without following symlinks and writes cache files atomically under hashed names. It records each file in its own `BEGIN IMMEDIATE` transaction. It runs the removal pass only after a complete listing and touches only `origin = 'sync'` rows.
- `mnv sync [--source NAME]` prints file lines on stdout and source failures on stderr. It exits 1 when any file or source fails.

## Task Commits

1. **Task 1: Sync a folder source twice, end to end** (tracer): `f3c2379` (feat)
2. **Task 2: Report changed, removed and failing files without stopping the sync** (TDD):
   - RED `36f8305` (test)
   - GREEN `117965d` (feat)

No refactor commit was needed.

## Test Counts (observed)

- After Task 1: `tests/test_cli_sync.py -k twice` gave 1 passed. The config tests (`test_config.py`, `test_cli_config.py`, `test_config_docs.py`) gave 122 passed. The full suite gave 1100 passed and 4 deselected.
- Task 2 RED: `tests/test_cli_sync.py` gave 7 failed and 7 passed.
- Task 2 GREEN: `tests/test_cli_sync.py` gave 14 passed. The four-file Task 2 verify gave 184 passed.
- Wave gate: `uv run --offline --frozen pytest` gave 1113 passed and 4 deselected (the `model` tests). `uv run --offline --frozen ruff check .` passed.

## TDD Gate Compliance

- **RED (Task 2):** the target was `test_sync_reports_changed_and_removed`, run from a pytest JUnit XML report. The classifier `gsd-tools check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`): 14 tests, 7 failing, exit 1.
- **Semantic assessment:** the target failed on its planned assertion. The output was `['changed\tteam\ta.txt\ta']`, but the test expects an extra `removed\tteam\tb.txt\tb` line, because no removal pass existed yet. There was no import, collection or fixture fault.
- **Tests already green at RED:** `twice`, `same_size_change`, `missing_root_removes_nothing`, `empty_folder_prints_nothing`, `source_option_selects_one_source`, `without_sources_is_an_error` and `control_characters_in_names`. Task 1 already specifies that behavior: SHA-256 compare, source errors, name order, `--source`, no-sources error and `strip_control_chars`. Task 1 was not cut back to force them red.
- **GREEN:** `117965d` descends from RED `36f8305`.
- **Task 1** is `type="tracer"` with no `tdd` flag, so it has one feat commit. Its test was written first and failed, because argparse rejected the unknown `sync` command. A classifier-valid RED needs an assertion failure, and an argparse rejection is not one.
- **Tracer gate:** the mode is `end-of-phase` and the verify is automated only. The verify was re-run after the Task 1 commit and passed, so the plan moved to Task 2 without a checkpoint.

## Files Created/Modified

- `src/mnv/manifest.py` (new): `MANIFEST_FILE`, `SCHEMA_VERSION`, `SCHEMA`, `ManifestError`, `open_manifest`, `meeting_slug`, `clash_hex`, `assign_meeting_id`, `now_utc`.
- `src/mnv/sources.py` (new): `SourceError`, `accepted`, `format_line`, `cache_name`, `write_cache`, `FolderListing`, `walk_folder`, `record_entry`, `SyncResult`, `sync`.
- `src/mnv/config.py`: `DATA_DIR_DEFAULT`, `DEFAULT_SUFFIXES`, `SOURCE_NAME`, `SOURCE_COMMON_FIELDS`, `SOURCE_TYPE_FIELDS`, `SOURCE_TYPES`, `source_fields`, `SourceConfig`, `Config.data_dir`, `Config.sources`, `Config.validate_sources`, `_file_sources`.
- `src/mnv/cli.py`: the `sync` subcommand with `--source NAME`, `_run_sync`, and `SourceError`, `ManifestError` and `sqlite3.Error` in the error tuple.
- `tests/test_cli_sync.py` (new): 14 tests. These are the 12 named in the plan, the tracer test, and `test_sync_error_keeps_the_existing_row`.

## Decisions Made

- **Unreadable `removed` row:** when a file is unreadable and its row is already `removed`, the row stays `removed`. So every row that is not removed keeps a cache copy.
- **Rolled-back `record_entry`:** a newly written cache file that no committed row points at is deleted again. A `changed` file overwrites its cache name in place, so if its commit fails, the next run sees a hash mismatch and rewrites it.
- **Plan over research:** WAL failure raises `ManifestError`, as the plan says (the research snippet raised `SourceError`). The plan adds no `skip_dir`, no environment overrides, no README rows and no `.gitignore` line. Those belong to 36-02 or are follow-up ideas.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Correctness] An unreadable file does not revive a `removed` row as `error`**
- **Found during:** Task 2
- **Issue:** The plan says "If a row exists, set its status to `error`". A `removed` row has no cache copy (`cache_path` NULL). Flipping it to `error` would give a row that is not removed but has no cache copy.
- **Fix:** `_mark_error` updates only rows with `status != 'removed'`.
- **Files modified:** `src/mnv/sources.py`
- **Verification:** `test_sync_error_keeps_the_existing_row` and the full sync suite pass.
- **Committed in:** `117965d`

**2. [Rule 2 - Correctness] Cache cleanup on a failed record transaction**
- **Found during:** Task 1
- **Issue:** Backstop 2 requires every committed row to stay consistent with its cache copy. Without cleanup, a ROLLBACK after `write_cache` would leave an orphan cache file for a new key.
- **Fix:** On any exception, `record_entry` rolls back only while a transaction is active, then deletes a cache file it wrote that no committed row points at. `open_manifest` also closes the connection on any setup failure, not only on the WAL check.
- **Files modified:** `src/mnv/sources.py`, `src/mnv/manifest.py`
- **Verification:** code review. The plan marks this as a backstop with no test.
- **Committed in:** `f3c2379`

**3. [Rule 2 - Test coverage] An extra test for the errored existing row**
- **Found during:** Task 2
- **Issue:** None of the twelve named tests covers the planned rule that an existing row keeps its SHA-256, cache copy and id after a read error.
- **Fix:** Added `test_sync_error_keeps_the_existing_row`.
- **Files modified:** `tests/test_cli_sync.py`
- **Committed in:** `36f8305`

---

**Total deviations:** 3 auto-fixed (all Rule 2).
**Impact on plan:** These are small correctness guards inside the planned functions. No scope was added.

## Issues Encountered

- `ruff check` flagged UP012 (`.encode("utf-8")`) and UP017 (`timezone.utc`). Both were fixed with `ruff --fix` before the Task 1 commit. `datetime.UTC` exists on Python 3.11, which CI uses.

## Known Stubs

None. Per the plan, `format` is stored but not yet sent to a reader. Readers come with ticket #76, and plans 36-03 and 36-04 track that check.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Plans 36-02 (environment overrides, README rows, credentials) and 36-03 (accepted files and the id clash tests) can now build on `SourceConfig`, `source_fields`, `record_entry` and `assign_meeting_id`. Plans 36-04 (`mnv add`) and 36-05 (Drive) can too.
- `requirements.ready-ids` marked only SRC-003 as ready. SRC-001 and SRC-002 stay open until the later plans that also declare them have finished.

## Self-Check: PASSED

- FOUND: `src/mnv/manifest.py`, `src/mnv/sources.py`, `src/mnv/config.py`, `src/mnv/cli.py`, `tests/test_cli_sync.py`
- FOUND commits: `f3c2379`, `36f8305`, `117965d`. The evaluation scope for plan 36-01 resolves to these three.
- The key-link patterns are present: `sync(config` in cli.py, `assign_meeting_id` and `data_dir` in sources.py, `DATA_DIR_DEFAULT` in config.py and `_run_sync` in cli.py.
- All Task 1 and Task 2 acceptance criteria were re-run and pass. So does the wave gate (pytest and ruff).
