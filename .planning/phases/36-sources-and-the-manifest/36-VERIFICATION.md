---
phase: 36-sources-and-the-manifest
verified: 2026-12-13T22:47:08Z
status: gaps_found
score: 54/55 must-haves verified (11/11 ticket acceptance checks MET)
covered_files:
  - ".planning/phases/36-sources-and-the-manifest/36-01-PLAN.md"
  - ".planning/phases/36-sources-and-the-manifest/36-01-SUMMARY.md"
  - ".planning/phases/36-sources-and-the-manifest/36-02-PLAN.md"
  - ".planning/phases/36-sources-and-the-manifest/36-02-SUMMARY.md"
  - ".planning/phases/36-sources-and-the-manifest/36-03-PLAN.md"
  - ".planning/phases/36-sources-and-the-manifest/36-03-SUMMARY.md"
  - ".planning/phases/36-sources-and-the-manifest/36-04-PLAN.md"
  - ".planning/phases/36-sources-and-the-manifest/36-04-SUMMARY.md"
  - ".planning/phases/36-sources-and-the-manifest/36-05-PLAN.md"
  - ".planning/phases/36-sources-and-the-manifest/36-05-SUMMARY.md"
  - "README.md"
  - "pyproject.toml"
  - "src/mnv/cli.py"
  - "src/mnv/config.py"
  - "src/mnv/gdrive.py"
  - "src/mnv/manifest.py"
  - "src/mnv/sources.py"
  - "src/mnv/upload.py"
  - "tests/test_cli_add.py"
  - "tests/test_cli_sync.py"
  - "tests/test_config_docs.py"
  - "tests/test_console_script.py"
  - "tests/test_gdrive.py"
  - "tests/test_manifest.py"
  - "tests/test_sources_config.py"
  - "uv.lock"
covered_digest: "v4:sha256:3c0859f7c2591401729df1dcd9872e00b0850c2e742b59e0417fcba4a9a8be39"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Two `mnv sync` runs on the same data_dir at once serialize on the manifest write lock (BEGIN IMMEDIATE, 30 s busy timeout) instead of corrupting rows or failing at once (plan 36-01, verification: backstop, edge SRC-001 concurrency)."
    status: partial
    reason: "When the manifest does not exist yet, concurrent runs fail at once with `mnv: error: database is locked` and exit 1 instead of waiting. Observed: three runs started together on an empty data_dir (`--source a`, `--source b`, `--source a`), 3 rounds out of 3, two of the three runs failed in each round within milliseconds. No rows were corrupted (integrity_check ok, the surviving run's rows are complete), and a rerun succeeds. Once the manifest exists, the same three runs serialize correctly (3 rounds: 600 rows, 600 distinct meeting ids, no error). A direct race of open_manifest alone failed at `PRAGMA journal_mode=WAL`, so the busy timeout is not honoured while the database is first created. No test covers two syncs on an empty data_dir."
    artifacts:
      - path: "src/mnv/manifest.py"
        issue: "open_manifest: first creation of manifest.sqlite (one failure located at line 53, `PRAGMA journal_mode=WAL`; other statements in open_manifest may also fail under the race) does not wait for a concurrent creator."
    missing:
      - "Make the first creation of the manifest wait or retry while another process is creating it, so concurrent first runs serialize instead of failing at once."
      - "A test that starts two `mnv sync` runs at once on an empty data_dir and asserts both exit 0 and all rows are present."
---

# Phase 36: Sources and the manifest Verification Report

**Phase Goal:** Deliver OpenSpec task group 5 (ticket #77): SRC-001 to SRC-004, `mnv sync`, `mnv add`, and the optional `gdrive` extra.
**Verified:** 2026-12-13T22:47:08Z
**Status:** gaps_found (one plan-declared edge truth fails partially; all 11 ticket acceptance checks are MET)
**Re-verification:** No, initial verification

Requirement text read from `openspec/changes/add-providers-and-readers/specs/sources/spec.md`. Person decisions from ticket comment 7 applied: an added file's source file id is its resolved absolute path, and its meeting id still comes from the file name; `mnv add --source <configured source>` is refused with one error line and exit 1.

## Goal Achievement

### Ticket acceptance checks and roadmap scenarios

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Drive source with a fake client (Doc in a subfolder, one `.vtt`): Doc exported as `text/plain`, `.vtt` downloaded, both cached, only scope `drive.readonly`, list calls set `supportsAllDrives` and `includeItemsFromAllDrives` | ✓ VERIFIED (MET) | Code: `src/mnv/gdrive.py:18` (SCOPES holds drive.readonly only), `gdrive.py:88-96` (scopes passed to both credential loaders), `gdrive.py:130-140` (list with both flags), `gdrive.py:173-174` (subfolders walked), `gdrive.py:186-189` (export_media text/plain; get_media); `src/mnv/sources.py:390-454` (_sync_drive caches both). Test: `tests/test_gdrive.py::test_drive_source_exports_doc_and_downloads_vtt` PASSED. |
| 2 | Folder with `a.txt`, `README.md`, `.DS_Store`, `notes.pdf`: `a.txt` new, others skipped; with `suffixes: [.txt, .md]` README.md also new | ✓ VERIFIED (MET) | Code: `src/mnv/sources.py:50-52` (no leading dot, exact suffix), `sources.py:354-358` (skipped line); default suffixes `src/mnv/config.py:26`, per source `config.py:148,220-221`. Test: `tests/test_cli_sync.py::test_sync_skips_files_that_are_not_accepted` PASSED (both runs asserted line by line). |
| 3 | Manifest columns; `<data_dir>/manifest.sqlite` in WAL; cache at `<data_dir>/cache/<source>/`; default data_dir `.mnv` | ✓ VERIFIED (MET) | Code: schema `src/mnv/manifest.py:18-37`, WAL enforced `manifest.py:50-54`, cache path `sources.py:166`, default `config.py:25,237`. Tests: `tests/test_cli_sync.py::test_sync_twice_reports_new_then_unchanged` (ten columns non-null, cache parent `cache/team`, journal_mode `wal` under default `.mnv`), `tests/test_manifest.py::test_manifest_is_wal_with_unique_meeting_ids`, `tests/test_sources_config.py::test_source_defaults` PASSED. |
| 4 | Two syncs of a folder with two transcripts: two `new`, then two `unchanged`, two rows | ✓ VERIFIED (MET) | Code: `src/mnv/sources.py:175-189` (same SHA-256 gives unchanged), `sources.py:190-225`. Test: `tests/test_cli_sync.py::test_sync_twice_reports_new_then_unchanged` PASSED. |
| 5 | One file changed and one deleted: `changed` and `removed`; removed cache copy gone | ✓ VERIFIED (MET) | Code: `src/mnv/sources.py:195`, `sources.py:288-324` (cache copy unlinked, row marked removed). Test: `tests/test_cli_sync.py::test_sync_reports_changed_and_removed` PASSED (asserts the cache copy no longer exists). |
| 6 | One readable and one unreadable file: readable cached, other line `error`, exit 1 | ✓ VERIFIED (MET) | Code: `src/mnv/sources.py:360-367`, `sources.py:46-47`, `src/mnv/cli.py:292-304`. Test: `tests/test_cli_sync.py::test_sync_unreadable_file_is_an_error_line` PASSED. |
| 7 | `Weekly Sync.txt` gives `weekly-sync`; `mnv add "notes/Weekly Sync.txt"` gives a row with source `upload`, id `weekly-sync` | ✓ VERIFIED (MET) | Code: `src/mnv/manifest.py:75-80`, `src/mnv/upload.py:22,25-77`. Tests: `tests/test_manifest.py::test_meeting_slug_rule` (10 cases), `tests/test_cli_add.py::test_add_upload_registers_weekly_sync` PASSED. |
| 8 | Two sources each with `Weekly Sync.txt`: `weekly-sync`, then `weekly-sync-<8 hex of sha256("<source>\n<source file id>")>` | ✓ VERIFIED (MET) | Code: `src/mnv/manifest.py:83-102`. Tests: `tests/test_cli_sync.py::test_sync_id_clash_across_two_sources` (hash computed independently: `weekly-sync-57ea6b9d`), `tests/test_manifest.py::test_clash_hex_matches_the_spec_formula` PASSED. |
| 9 | Drive file renamed, same file id: no new row, meeting id kept | ✓ VERIFIED (MET) | Code: Drive file id is the key `src/mnv/sources.py:436-437`; same SHA-256 updates the name only `sources.py:175-189`. Test: `tests/test_gdrive.py::test_drive_rename_keeps_row_and_meeting_id` PASSED. |
| 10 | `mnv add --source <configured source>`: one error line, exit 1; unaccepted or dot-prefixed file: one error line | ✓ VERIFIED (MET) | Code: `src/mnv/upload.py:45-46`, `upload.py:53-57` (checks run before the manifest opens), `src/mnv/cli.py:211-215`. Tests: `tests/test_cli_add.py::test_add_refuses_configured_source`, `test_add_refuses_unaccepted_or_dot_file` (notes.pdf, README.md, .hidden.txt, .DS_Store) PASSED; each asserts exit 1, empty stdout, exactly one stderr line, no `.mnv` created. |
| 11 | Base install works without the `gdrive` extra; the extra exists with google-api-python-client and google-auth | ✓ VERIFIED (MET) | Code: `pyproject.toml:20-21` (extra only; base dependencies unchanged); every Google import is inside a function (`src/mnv/gdrive.py:63-65,73-80`). The test environment has no `google`, `googleapiclient` or `httplib2` module installed and the full suite passes there. `uv lock --check` passes. Tests: `tests/test_gdrive.py::test_importing_cli_loads_no_google_module`, `test_drive_without_extra_is_one_error_line` PASSED. |
| 12 | `mnv sync --source NAME` works | ✓ VERIFIED | `src/mnv/cli.py:163,292-304`, `src/mnv/sources.py:457-470`. Tests: `test_sync_source_option_selects_one_source`, `test_sync_source_option_checks_only_that_source` PASSED. |
| 13 | Folder sources recursive; symlinks not followed | ✓ VERIFIED | `src/mnv/sources.py:106-146`. Tests: `test_sync_twice_reports_new_then_unchanged` (subfolder file), `test_sync_skips_symlinks_without_reading_targets` PASSED. |
| 14 | Drive includes subfolders | ✓ VERIFIED | `src/mnv/gdrive.py:152-153,173-174`. Test: `test_drive_source_exports_doc_and_downloads_vtt` lists `root1` and `sub1` and caches the Doc from the subfolder. |

### Plan must-have truths not already covered above

Plan truths that restate rows 1-14 are merged into those rows (plan 36-01: 5; 36-03: 3; 36-04: 3; 36-05: 4). The 41 others:

| Plan | Truth (short) | Status | Evidence (all tests PASSED) |
|------|---------------|--------|------------------------------|
| 36-01 | Each new or changed file has a byte-identical cache copy | ✓ VERIFIED | `test_sync_twice_reports_new_then_unchanged`, `test_sync_reports_changed_and_removed` |
| 36-01 | No source configured: one `no sources configured` line, exit 1 | ✓ VERIFIED | `test_sync_without_sources_is_an_error` |
| 36-01 | Sources synced in name order | ✓ VERIFIED | `test_sync_source_option_selects_one_source` (b declared first, a printed first) |
| 36-01 | Same-size, same-mtime rewrite is `changed` | ✓ VERIFIED | `test_sync_detects_a_same_size_change` |
| 36-01 | Emptied folder: one `removed` per file; missing folder: one error, removes nothing | ✓ VERIFIED | `test_sync_removes_every_file_of_an_emptied_folder`, `test_sync_missing_root_removes_nothing` |
| 36-01 | Control characters in names print as one line; raw name kept | ✓ VERIFIED | `test_sync_control_characters_in_names`, `test_sync_unicode_line_separators_in_names` |
| 36-01 | Sorted order; `removed` lines last | ✓ VERIFIED | `test_sync_lists_removed_lines_last` |
| 36-01 | (backstop) Two concurrent syncs serialize, never fail at once | ✗ FAILED (partial) | See Gaps: fails at once when the manifest is first created; holds once it exists (observed). |
| 36-01 | (backstop) Interrupted sync leaves committed rows consistent, no partial cache file, next run picks up the rest | ✓ VERIFIED (observed) | A sync over 400 files of 2.7 MB was killed with SIGKILL after 0.4 s: 72 committed rows, every row's cache copy matched its SHA-256, no unreferenced or temporary file in the cache; the rerun printed 328 `new` and 72 `unchanged`, exit 0. Supporting tests: `test_sync_cache_write_failure_does_not_stop_the_others`, `test_failed_commit_keeps_the_committed_cache_copy`. |
| 36-02 | `MNV_SOURCES__TEAM__PATH` and `MNV_DATA_DIR` overrides | ✓ VERIFIED | `test_source_path_override_reaches_sync`, `test_data_dir_override_moves_the_manifest` |
| 36-02 | Typo key fails with one line naming it | ✓ VERIFIED | `test_invalid_source_override_names_the_key` (`unknown key sources.team.pth`), `test_invalid_source_values_name_the_key` |
| 36-02 | gdrive fields load; cross-type keys are unknown | ✓ VERIFIED | `test_drive_source_fields_load`, `test_invalid_source_values_name_the_key` |
| 36-02 | `credentials_env` is a credential, never printed | ✓ VERIFIED | `test_drive_credential_value_is_redacted`, `test_source_name_holding_a_credential_is_redacted`, `test_file_source_name_holding_a_credential_is_redacted` |
| 36-02 | `mnv config check` reports an incomplete source | ✓ VERIFIED | `test_config_check_reports_incomplete_source`, `test_validate_sources_reports_missing_keys`, `test_config_check_reports_unset_source_credentials_variable` |
| 36-02 | List fields refuse scalar overrides; empty list invalid | ✓ VERIFIED | `test_invalid_source_override_names_the_key` |
| 36-02 | README table derived from schema constants | ✓ VERIFIED | `tests/test_config_docs.py` (uses `SOURCE_COMMON_FIELDS`, `SOURCE_TYPE_FIELDS`, `DATA_DIR_DEFAULT`) |
| 36-02 | Source name rule | ✓ VERIFIED | `test_source_name_rule` (Team, a/b, a__b and others) |
| 36-03 | Skipped files get no row and no cache copy | ✓ VERIFIED | `test_sync_skips_files_that_are_not_accepted` |
| 36-03 | Dot folder, FIFO, data_dir inside the source skipped and not entered | ✓ VERIFIED | `test_sync_skips_dot_folders_and_special_files`, `test_sync_skips_the_data_dir_inside_a_source` |
| 36-03 | No-longer-accepted file prints `skipped` and `removed`; cache copy deleted | ✓ VERIFIED | `test_sync_no_longer_accepted_file_is_removed` |
| 36-03 | Move inside one source: new key with clash id, old row keeps its id | ✓ VERIFIED | `test_sync_folder_move_gets_new_key_and_clash_id` |
| 36-03 | Source `format` stored, NULL when absent, refreshed on unchanged rows | ✓ VERIFIED | `test_sync_stores_source_format` |
| 36-03 | `.txt` skipped; `a.tar.txt` gives `a-tar` | ✓ VERIFIED | `test_sync_suffix_edges` |
| 36-03 | `README` skipped; 0-byte `empty.txt` is `new` with size 0 | ✓ VERIFIED | `test_sync_suffix_edges` |
| 36-03 | Suffix match exact and case-sensitive | ✓ VERIFIED | `test_sync_suffix_case_is_exact` |
| 36-03 | `skipped` lines in sorted label order | ✓ VERIFIED | `test_sync_skips_files_that_are_not_accepted` |
| 36-03 | Empty slug gives `meeting`, then `meeting-<8 hex>` | ✓ VERIFIED | `test_empty_slug_gives_meeting_then_a_clash_suffix` |
| 36-03 | Non-ASCII letters kept; NFC first | ✓ VERIFIED | `test_meeting_slug_rule`, `test_meeting_slug_input_is_really_decomposed`, `test_sync_unicode_names_keep_letters` |
| 36-03 | (backstop) File deleted between listing and reading: error for that file only; next sync marks it removed | ✓ VERIFIED (observed) | Scripted run deleting `b.txt` after the listing: `error team b.txt No such file or directory`, `a.txt` still synced, exit 1; next sync printed `removed team b.txt b`, exit 0. |
| 36-03 | (backstop) Two processes never assign the same meeting id | ✓ VERIFIED (observed) | `meeting_id` UNIQUE (`src/mnv/manifest.py:30`), assignment inside `BEGIN IMMEDIATE` (`sources.py:170-193`). Observed: 3 rounds of three concurrent syncs of two sources with 300 same-named files each gave 600 rows and 600 distinct ids; on a fresh manifest the losing runs failed loudly rather than duplicating. `test_manifest_is_wal_with_unique_meeting_ids` asserts IntegrityError on a duplicate id. |
| 36-04 | Another valid `--source` name such as `inbox` works | ✓ VERIFIED | `test_add_other_source_name` |
| 36-04 | `--format READER` stored as given; NULL without it | ✓ VERIFIED | `test_add_stores_format` |
| 36-04 | Added rows are never marked removed by a sync | ✓ VERIFIED | `test_added_rows_survive_a_sync_of_a_same_named_source` |
| 36-04 | The added file keeps its bytes and modified time | ✓ VERIFIED | `test_add_never_writes_the_input_file` |
| 36-04 | STATE.md lists the three #76 checks as pending, no skipped test stands in | ✓ VERIFIED | `.planning/STATE.md:140-142`; no skip or xfail in the phase test files |
| 36-04 | Adding twice: `unchanged`, one row; after a change: `changed`, same id | ✓ VERIFIED | `test_add_twice_is_unchanged` |
| 36-05 | Drive file id is the key; a Doc keeps its whole name for the id; Doc cache ends `.txt` | ✓ VERIFIED | `test_drive_source_exports_doc_and_downloads_vtt` (`q3-plan-v2-1`) |
| 36-05 | Rename with a new suffix replaces the cache copy on the same row | ✓ VERIFIED | `test_drive_rename_with_new_suffix_replaces_cache_copy` |
| 36-05 | Shortcuts, other Google types, unaccepted suffixes, dot names skipped | ✓ VERIFIED | `test_drive_skips_shortcuts_other_google_files_and_unaccepted_names` |
| 36-05 | Download error is one file's error, exit 1; failed or incomplete listing removes nothing | ✓ VERIFIED | `test_drive_download_error_is_an_error_line`, `test_drive_transport_errors_are_error_lines`, `test_drive_listing_failure_removes_nothing`, `test_drive_incomplete_search_removes_nothing` |
| 36-05 | Without the extra: one error naming `uv sync --extra gdrive`, folder sources still sync; unset `credentials_env`: one line naming the variable | ✓ VERIFIED | `test_drive_without_extra_is_one_error_line`, `test_drive_unset_credentials_variable_is_one_error_line`, `test_drive_bad_credentials_file_never_prints_its_path` |
| 36-05 | A Drive file listed twice is fetched once, one row | ✓ VERIFIED | `test_drive_file_listed_twice_is_one_row` |

**Score:** 54/55 must-haves verified (14 rows above plus 41 plan truths; 1 partial failure). Ticket acceptance checks: 11/11 MET. Present-but-behavior-unverified: 0.

### Prohibitions (judgment tier, flagged)

Each prohibition below is `unverified-prohibition — human review recommended`. The verifier's verdict is an LLM judgment and is not authoritative.

| Plan | Prohibition | LLM-judge verdict | Evidence |
|------|-------------|-------------------|----------|
| 36-01 | MUST NOT delete, rename or write any file inside a configured source folder | HOLDS (non-authoritative) | Source files are only read (`scandir`, `read_bytes`, `stat`); writes and unlinks target `<data_dir>` only (`src/mnv/sources.py:79-96,238-241,311-319`). Tests `test_sync_never_writes_to_the_source_folder`, `test_add_never_writes_the_input_file` PASSED. |
| 36-01 | MUST NOT mark rows removed or delete cache copies when a listing failed or was incomplete | HOLDS (non-authoritative) | `src/mnv/sources.py:383-386,449-452` return before `_remove_missing`. Tests `test_sync_missing_root_removes_nothing`, `test_sync_unreadable_subfolder_removes_nothing`, `test_drive_listing_failure_removes_nothing`, `test_drive_incomplete_search_removes_nothing` PASSED. |
| 36-03 | MUST NOT give a meeting id once assigned to one key to any other key, even after removal | HOLDS (non-authoritative) | `meeting_id` UNIQUE (`src/mnv/manifest.py:30`); removed rows are updated, never deleted (no `DELETE` on `files` anywhere in `src/mnv`); `assign_meeting_id` checks every row, removed ones included (`manifest.py:96-102`). Tests `test_assign_meeting_id_falls_back_to_longer_suffixes`, `test_sync_folder_move_gets_new_key_and_clash_id`, `test_sync_reappearing_file_keeps_its_id` PASSED. |

### Pending until #76 (readers) lands, not gaps

Ticket #76 (the readers) is not merged. Per the person decision in ticket comment 7, these checks are pending and do not affect this verdict. They are tracked in `.planning/STATE.md:140-142`:

- SRC-005: a source `format` reaches the reader through `mnv sync` (this phase stores it; `test_sync_stores_source_format`).
- SRC-005: `mnv add --format` selects the reader (this phase stores it; `test_add_stores_format`).
- SRC-009: `mnv sync` and `mnv add` print one parse-summary line per file read.

### Required Artifacts

`gsd-tools query verify.artifacts` on all five plans: 22/22 passed. Substance and wiring checked by reading the code.

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/manifest.py` | WAL manifest, schema, id rule, clash | ✓ VERIFIED | Used by sources.py and upload.py; see the gap for first-creation concurrency |
| `src/mnv/sources.py` | Folder and Drive sync, cache, lines | ✓ VERIFIED | Called by `cli._run_sync` |
| `src/mnv/gdrive.py` | Read-only Drive client, list, fetch | ✓ VERIFIED | Called by `sources._sync_drive` |
| `src/mnv/upload.py` | `mnv add` | ✓ VERIFIED | Called by `cli._run_add` |
| `src/mnv/config.py` | `data_dir`, `sources`, Drive fields, overrides | ✓ VERIFIED | Loaded by `cli.main` |
| `src/mnv/cli.py` | `sync` and `add` subcommands | ✓ VERIFIED | Console script `mnv` |
| `pyproject.toml`, `uv.lock` | `gdrive` extra | ✓ VERIFIED | `uv lock --check` passes; `git status` stayed clean after `uv run` |

### Key Link Verification

`gsd-tools query verify.key-links` on all five plans: 14/14 verified.

| From | To | Via | Status |
|------|----|-----|--------|
| `cli._run_sync` | `sources.sync` | direct call; exit 1 on `result.failed` | WIRED |
| `cli._run_add` | `upload.add_file` | direct call | WIRED |
| `sources.sync` | `_sync_drive` / `_sync_folder` | by `source.type` | WIRED |
| `_sync_drive` | `gdrive.open_drive`, `list_tree`, `fetch` | direct calls | WIRED |
| `record_entry` | `manifest.assign_meeting_id` | direct call in the write transaction | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| sync output lines | status, meeting id | manifest row from `record_entry` after reading the source bytes | Yes | ✓ FLOWING |
| cache copies | file bytes | `Path.read_bytes` or Drive `fetch` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

Run with the installed `mnv` console script in throwaway folders outside the repo.

| Behavior | Result | Status |
|----------|--------|--------|
| Run A: `mnv sync` over `a.txt` and `sub/b.vtt` | `new team a.txt a`, `new team sub/b.vtt b`, exit 0; two cache files | ✓ PASS |
| Run A continued: edit `a.txt`, delete `sub/b.vtt`, `mnv sync` | `changed team a.txt a`, `removed team sub/b.vtt b`, exit 0; one cache file left; removed row has no cache_path | ✓ PASS |
| Run B: `mnv sync` twice over `a.txt`, `README.md`, `.DS_Store` | run 1 `skipped .DS_Store`, `skipped README.md`, `new a.txt`; run 2 the same with `unchanged a.txt`; exit 0 | ✓ PASS |
| Run B: `mnv add "notes/Weekly Sync.txt"` | `new upload <absolute path> weekly-sync`, exit 0; row source `upload` | ✓ PASS |
| Run B: `mnv add notes/x.pdf --source team` (configured) | one line `mnv: error: source team is configured in sources; ...`, exit 1 | ✓ PASS |
| Run B: `mnv add notes/x.pdf` | one line `mnv: error: notes/x.pdf: not an accepted file ...`, exit 1 | ✓ PASS |
| Run B: `mnv sync --source team`; `PRAGMA journal_mode` | team lines only; `wal` | ✓ PASS |
| Three concurrent syncs, empty data_dir (3 rounds) | two of three exit 1 with `database is locked` each round | ✗ FAIL (gap) |
| Three concurrent syncs, manifest already created (3 rounds) | all exit 0; 600 rows, 600 distinct ids, integrity ok | ✓ PASS |
| SIGKILL a sync after 0.4 s, then rerun | 72 consistent rows, no stray file; rerun 328 new, 72 unchanged | ✓ PASS |

### Probe Execution

No probe scripts declared or present for this phase. Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| SRC-001 Configured sources | 36-01, 36-02, 36-03, 36-05 | ✓ SATISFIED (scenario); edge gap | Checks 1, 13, 14; config tests. The concurrency gap is a plan edge truth filed under SRC-001. |
| SRC-002 Accepted files | 36-03, 36-04 | ✓ SATISFIED | Checks 2, 10 |
| SRC-003 Sync and the manifest | 36-01 | ✓ SATISFIED | Checks 3, 4, 5, 6, 12 |
| SRC-004 Upload and meeting ids | 36-03, 36-04, 36-05 | ✓ SATISFIED | Checks 7, 8, 9, 10 (`--format` stored; reader choice pending #76) |

No orphaned requirements: REQUIREMENTS.md maps only SRC-001 to SRC-004 to this phase; SRC-005 to SRC-009 belong to #76.

### Anti-Patterns Found

None. No `TBD`, `FIXME`, `XXX`, `TODO`, `HACK` or placeholder text in the changed source and test files, and no skip or xfail in the phase test files. Code review: the current `36-REVIEW.md` lists one Warning (WR-01, path-string comparison of the data folder); `36-REVIEW-FIX.md` records it fixed in commit 9a13d09 and ends with "No finding is left open". The WR-01 tests (`test_sync_refuses_a_source_folder_that_is_the_cache_through_a_link`, `test_sync_never_enters_the_cache_through_a_linked_folder`) pass.

### Test and Lint Results

- `uv run pytest`: 1252 passed, 4 deselected (the `model` marker), 0 skipped, 0 failed.
- Phase test files (`test_cli_sync`, `test_cli_add`, `test_gdrive`, `test_manifest`, `test_sources_config`, `test_config_docs`): 162 passed.
- Targeted `-v` run of the 18 tests that prove checks 1-11: 30 items, 30 passed.
- `uv run ruff check .`: All checks passed.
- `uv lock --check`: passes.

### Human Verification Required

These do not decide the status (the gap does), but they need a person:

1. **Shared-drive folder against the real Drive API.** With `uv sync --extra gdrive` and a real service account, configure a `gdrive` source with a shared-drive folder id and run `mnv sync --source <name>`. Expected: files in the folder and its subfolders are listed, Docs arrive as `text/plain` exports, other accepted files download, lines say `new`, exit 0. Why human: needs a real account and the network (36-VALIDATION.md, Manual-Only Verifications).
2. **Three judgment-tier prohibitions** in the table above: each is `unverified-prohibition — human review recommended`.

### Gaps Summary

One gap, outside the 11 ticket acceptance checks. Plan 36-01 declares that two `mnv sync` runs on one data_dir serialize instead of failing at once. That holds once the manifest exists. It fails when the runs start together on an empty data_dir: the losing runs exit 1 at once with `database is locked`, because the first creation of the manifest (inside `open_manifest`; one failure located at `src/mnv/manifest.py:53`) does not wait for the busy timeout. No data is corrupted and a rerun succeeds, so the impact is low, but the truth as written is not met and no test covers it. No later phase in this milestone covers it, so it is not deferred.

If the team accepts this edge as is, add an override to this file's frontmatter:

```yaml
overrides:
  - must_have: "Two mnv sync runs on the same data_dir at once serialize on the manifest write lock instead of corrupting rows or failing at once"
    reason: "Only the first creation of the manifest races; runs fail loudly without corruption and a rerun succeeds"
    accepted_by: "<name>"
    accepted_at: "<ISO timestamp>"
```

---

_Verified: 2026-12-13T22:47:08Z_
_Verifier: Claude (gsd-verifier)_
