---
phase: 36-sources-and-the-manifest
plan: "05"
subsystem: sources
tags: [google-drive, gdrive, sync, manifest, optional-extra, uv-lock]

requires:
  - phase: 36-sources-and-the-manifest
    provides: "36-01: `record_entry` (incl. the cache rename on a suffix change), `accepted`, `format_line`, `_mark_error`, `_remove_missing`; 36-02: `SourceConfig.folder_ids`, `credentials_env`, Drive id validation and credential redaction; 36-03: meeting id rule with `strip_suffix`"
provides:
  - "`src/mnv/gdrive.py`: `SCOPES`, `FOLDER_MIME`, `DOC_MIME`, `SHORTCUT_MIME`, `APPS_PREFIX`, `LIST_FIELDS`, `DriveError`, `DriveFile`, `DriveListing`, `open_drive`, `list_tree`, `fetch`"
  - "`mnv sync` handles `type: gdrive` sources (SRC-001 Drive scenario, SRC-004 Renamed on Drive)"
  - "Optional extra `gdrive` = google-api-python-client==2.204.1 + google-auth==2.63.5, locked in uv.lock"
affects: [36-verification, ticket-76-readers]

actuals:
  tokens: 24400
  tasks: 3
  commits: 8
plan_head_before: 95ab9221f804ced1d9203e929ca1fdb9f6c3d572
plan_head_after: 47a63a90108f4394e90a42ee0d24515d131f7358

tech-stack:
  added: ["google-api-python-client==2.204.1 (optional extra gdrive)", "google-auth==2.63.5 (optional extra gdrive)"]
  patterns:
    - "Optional-extra modules are imported only inside functions; a subprocess test proves `import mnv.cli` loads no Google module"
    - "Drive tests replace the Google library in sys.modules with fakes that reject unknown keywords like the real discovery client"
    - "A source whose listing is incomplete reports source errors and skips the removal pass"

key-files:
  created:
    - src/mnv/gdrive.py
    - tests/test_gdrive.py
  modified:
    - src/mnv/sources.py
    - pyproject.toml
    - uv.lock
    - tests/test_console_script.py
    - README.md

key-decisions:
  - "36-05: Drive rows are keyed by Drive file id; the output label is the Drive path of names, and a removed Drive row is printed by its stored name"
  - "36-05: a Drive folder whose name starts with `.` is printed `skipped` with a trailing `/` and not entered, the same rule as folder sources"
  - "36-05: credential failures use fixed texts only (cannot read the credentials file / credentials type must be ... / cannot load the credentials); loader and JSON messages are never passed on"
  - "36-05: Task 1 landed only the tracer slice; the rest of Task 1's action moved into Task 2's GREEN commit so Task 2 had a real RED"

patterns-established:
  - "Drive failure tests check that no row becomes `removed`, and a final complete listing proves the removal pass still runs"

requirements-completed: [SRC-001, SRC-004]

coverage:
  - id: D1
    description: "A Drive source exports a Doc in a subfolder as text/plain, downloads a .vtt, caches both, asks only for drive.readonly, and every list call sets supportsAllDrives and includeItemsFromAllDrives"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_source_exports_doc_and_downloads_vtt"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_authorized_user_credentials_use_readonly_scope"
        status: pass
    human_judgment: false
  - id: D2
    description: "A Drive rename with the same id keeps the row and meeting id; a suffix rename replaces the cache copy"
    requirement: SRC-004
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_rename_keeps_row_and_meeting_id"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_rename_with_new_suffix_replaces_cache_copy"
        status: pass
    human_judgment: false
  - id: D3
    description: "Dot names, shortcuts, other Google types and unaccepted suffixes are skipped; a file listed twice is one row"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_skips_shortcuts_other_google_files_and_unaccepted_names"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_file_listed_twice_is_one_row"
        status: pass
    human_judgment: false
  - id: D4
    description: "A failed download is one error line and exit 1; a failed page or incompleteSearch is one source error, exit 1, and removes nothing"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_download_error_is_an_error_line"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_listing_failure_removes_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_incomplete_search_removes_nothing"
        status: pass
    human_judgment: false
  - id: D4b
    description: "A Drive folder id outside [A-Za-z0-9_-]+ never enters the q string; the listing is incomplete and nothing is removed (T-36-19)"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_folder_id_outside_the_id_alphabet_is_never_queried"
        status: pass
    human_judgment: false
  - id: D5
    description: "Missing extra, unset credentials variable and bad key files give one error line without the key-file path; importing mnv.cli loads no Google module"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_without_extra_is_one_error_line"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_unset_credentials_variable_is_one_error_line"
        status: pass
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_bad_credentials_file_never_prints_its_path"
        status: pass
      - kind: unit
        ref: "tests/test_gdrive.py#test_importing_cli_loads_no_google_module"
        status: pass
    human_judgment: false
  - id: D6
    description: "pyproject declares the gdrive extra with exact pins, uv.lock matches it, the base dependency list is unchanged and the README explains `uv sync --extra gdrive`"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_console_script.py#test_entry_point_declared"
        status: pass
      - kind: other
        ref: "uv lock --check"
        status: pass
    human_judgment: false
  - id: D7
    description: "A live Drive folder, including a shared-drive root under the default corpora, lists and syncs with a real key"
    verification: []
    human_judgment: true
    rationale: "Tests never use the network; whether `'<shared drive root id>' in parents` works under the default corpora was not checked against the live API (RESEARCH assumption)"

duration: 9min
completed: 2026-12-13
status: complete
---

# Phase 36 Plan 05: Google Drive source and the gdrive extra Summary

**`mnv sync` reads `type: gdrive` sources with the drive.readonly scope only, across subfolders and shared drives. It exports Google Docs as text/plain and keeps the meeting id when a file is renamed on Drive. All of it is tested offline through fake Google modules. The optional `gdrive` extra (google-api-python-client 2.204.1, google-auth 2.63.5) is pinned and locked.**

## Performance

- **Duration:** 9 min, measured from the recorded start; context reading before that is not counted
- **Started:** 2026-12-13T16:20:57Z
- **Completed:** 2026-12-13T16:30:18Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments
- `src/mnv/gdrive.py` adds the Drive client. It loads service-account or authorized-user keys with one scope. It lists folders depth-first with paging, a visited set, dedupe by Drive id and a folder-id guard. It exports Docs and downloads other files. Every Google import sits inside a function.
- `sources.sync()` sends `gdrive` sources to `_sync_drive`. This fixes the `Path(None)` TypeError that 36-02 logged in deferred-items.md. Dot names, shortcuts and other Google types print `skipped`. A failed download prints an `error` line and the row is kept. A failed page or `incompleteSearch` turns the removal pass off.
- SRC-004 "Renamed on Drive": the same Drive id keeps its row and meeting id. A suffix rename moves the cache copy, through the 36-01 rule that already existed.
- The optional extra `gdrive` is declared and `uv.lock` is regenerated. The lock diff has additions only. The base install and the full suite run without the extra.

## Task Commits

1. **Task 1: Sync a Drive source through fake Google modules (tracer)**: `e5ab3df` (feat)
2. **Task 2: Drive renames, skips, failures, the missing extra and lazy import (TDD)**
   - RED: `3a45658` (test)
   - Test correction: `680e30f` (test)
   - GREEN: `656ea26` (feat)
3. **Task 3: Ship the optional gdrive extra, regenerate uv.lock and document it**: `f7ca857` (chore)
4. **Follow-up test for the folder-id guard (T-36-19):** `47a63a9` (test)

**Plan metadata:** `f5845c3` (SUMMARY), `e071bd9` (state, roadmap, requirements), and the docs commit that carries this update

## Files Created/Modified
- `src/mnv/gdrive.py`: Drive scope, credentials, recursive listing, export and download (new)
- `src/mnv/sources.py`: `_sync_drive` and the `gdrive` dispatch in `sync`. `_remove_missing` gains `label_column`; folder output is unchanged.
- `tests/test_gdrive.py`: `fake_drive` fixture and 14 tests: the 13 the plan names plus the folder-id guard test. That makes 17 cases with the parametrised credentials test. (new)
- `pyproject.toml`: `[project.optional-dependencies] gdrive`
- `uv.lock`: regenerated by `uv lock` (15 packages added, none changed)
- `tests/test_console_script.py`: `optional-dependencies` assertion
- `README.md`: Drive paragraph with `uv sync --extra gdrive`
- `.planning/phases/36-sources-and-the-manifest/deferred-items.md`: 36-02's TypeError item marked resolved

## Decisions Made
- A removed Drive row is printed by its stored `name`. The Drive id is not readable. This follows the plan.
- A Drive folder whose name starts with `.` is reported `skipped` as `<name>/` and not entered. This matches folder sources and SRC-002 ("names starting with `.`").
- A key file whose JSON is not an object (`[1]`) gives the "credentials type" error. Before this check, `info.get` would have crashed on it.
- A loader `ValueError`, `GoogleAuthError` or `OSError` becomes the fixed text `cannot load the credentials`. The fake service-account loader puts the file path into its ValueError, as google-auth does. The test proves the path never reaches the output.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] A test expected a status the failed sync never writes**
- **Found during:** Task 2 GREEN
- **Issue:** The two removes-nothing tests expected `unchanged` for the Doc row. The failed sync never lists or processes that row, so it keeps `new` from the first sync.
- **Fix:** Both tests now assert the exact per-row statuses (`d1: new`, `v1: unchanged`). The claim that no row becomes `removed` is unchanged. A mutation that runs the removal pass after an incomplete listing makes both tests fail.
- **Files modified:** tests/test_gdrive.py
- **Committed in:** `680e30f`

**2. [Process] Task 1 kept to the tracer slice**
- **Issue:** Task 1's action describes the whole Drive branch. Built that way, every Task 2 test would pass on arrival and the TDD task would have no RED.
- **Fix:** Task 1 built only what the tracer test exercises: the service-account key, recursive listing with both list flags, export and download, and the Doc and suffix rules. The authorized-user key, failure handling, skips, dedupe, the missing extra, the unset variable and the removal label moved into Task 2's GREEN commit. The end state matches the plan.

### Additions within scope
- `test_drive_listing_failure_removes_nothing` ends with a complete listing that omits the Doc. It asserts `removed<TAB>drive<TAB>Q3 plan v2.1<TAB>q3-plan-v2-1`. Without this, the "removes nothing" tests could pass even if there were no Drive removal pass.
- `test_drive_download_error_is_an_error_line` also shows that a synced file that later fails keeps its row (status `error`) and its cache copy.
- `test_drive_file_listed_twice_is_one_row` also lists `root1` again as a child of `root2`, to cover the visited set.
- `test_drive_bad_credentials_file_never_prints_its_path` is parametrised over bad JSON, a non-object, an unknown type and a loader failure.
- `test_drive_folder_id_outside_the_id_alphabet_is_never_queried` (`47a63a9`, added after GREEN): a folder id from the API such as `x' or 'y` never enters the `q` string. It gives one source error and removes nothing. No named test reached the guard for threat T-36-19, and disabling the guard makes this test fail.

**Total deviations:** 1 auto-fixed (Rule 1, a test expectation) and 1 process re-ordering.
**Impact on plan:** None on scope. Every artifact and export named in the plan exists.

## TDD Gate Compliance

- **RED (`3a45658`):** 16 cases ran: 12 failed and 4 passed. Command: `uv run --offline --frozen pytest -q tests/test_gdrive.py --junitxml=...`. The target was `test_drive_skips_shortcuts_other_google_files_and_unaccepted_names`. `gsd_run check tdd-red-evidence` on the JUnit report returned `RED_EVIDENCE_OK` (`target_test_failed`).
- **Semantic assessment:** The target failed on its planned output assertion: `new<TAB>drive<TAB>.draft<TAB>draft` appeared where `skipped<TAB>drive<TAB>.draft` was expected. It was not an import or fixture error.
- **Passed on arrival:** the rename and suffix-rename tests (36-01's `record_entry` already keeps the row and moves the cache copy), the lazy-import test, and the Task 1 test.
- **GREEN (`656ea26`):** all 16 cases pass. The `test(36-05)` correction `680e30f` comes between RED and GREEN.
- **REFACTOR:** none needed.

## Issues Encountered
None.

## User Setup Required
None for the tests. To use a real Drive folder:
1. Run `uv sync --extra gdrive`.
2. Share the folders with the service account, or use an authorized-user file.
3. Put the key file's path in the variable named by `credentials_env`.

## Next Phase Readiness
- Phase 36 has all five plans complete and is ready for verification.
- Item D7 (live Drive with a shared-drive root) needs a person with real credentials. Tests cannot cover it.
- The three checks blocked by #76 (readers) are still tracked in STATE.md. This plan does not change them.

## Self-Check: PASSED
- Files found: src/mnv/gdrive.py, src/mnv/sources.py, tests/test_gdrive.py, pyproject.toml, uv.lock, tests/test_console_script.py, README.md
- Commits found on HEAD: e5ab3df, 3a45658, 680e30f, 656ea26, f7ca857, 47a63a9
- `uv lock --check`: passed. `uv sync --locked`: passed. `uv run --offline --frozen ruff check .`: passed.
- `uv run --offline --frozen pytest`: 1221 passed, 4 deselected (model tests), after `47a63a9`.
- `uv run --offline --frozen pytest -q tests/test_console_script.py tests/test_config_docs.py tests/test_gdrive.py`: 29 passed before `47a63a9`. `tests/test_gdrive.py` alone now has 17 passing cases.
- The `docs(36-05)` commit `e071bd9` came from `gsd_run query commit` and has no `Co-Authored-By` line. History is not rewritten.
- README.md contains `uv sync --extra gdrive`.

---
*Phase: 36-sources-and-the-manifest*
*Completed: 2026-12-13*
