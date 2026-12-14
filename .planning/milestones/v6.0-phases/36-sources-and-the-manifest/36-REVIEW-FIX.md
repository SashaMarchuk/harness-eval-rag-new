---
phase: 36-sources-and-the-manifest
fixed_at: 2026-12-13T22:10:36Z
review_path: .planning/phases/36-sources-and-the-manifest/36-REVIEW.md
iteration: 3
findings_in_scope: 16
fixed: 14
skipped: 0
declined_info: 2
status: all_fixed
---

# Phase 36: Code Review Fix Report

**Fixed at:** 2026-12-13T22:10:36Z
**Source review:** .planning/phases/36-sources-and-the-manifest/36-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 9 (CR-01, CR-02, WR-01 to WR-07; scope `critical_warning`)
- Fixed: 9
- Skipped: 0
- Out of scope: IN-01, IN-02, IN-03 (Info). They stay open in REVIEW.md.

Each fix has its own commit. CR-01 and WR-03 each have one follow-up commit. Each commit adds a regression test, and each test failed before its fix. No existing assertion was removed or weakened. Three existing test parts were extended:
- the `fake_drive` fixture (a fake `httplib2` module and a fake `googleapiclient.errors.Error`);
- the `GOOGLE_MODULES` list (`httplib2` added);
- the `test_meeting_slug_rule` parameter list (four new cases).

The Drive tests use only the fake Google modules in `tests/test_gdrive.py`.

## Verification

The fixes were made and committed in two isolated review-fix worktrees (`.claude/worktrees/rf-36-…`), one per round. Per-fix checks (targeted pytest and `ruff check src tests`) ran there, against each worktree's own `.venv` (`mnv.__file__` checked). Each time the branch was fast-forwarded and the worktree removed. The final gates ran in the main t77 checkout, after the last fast-forward (HEAD `5db97e9`):

- `uv run ruff check .`: All checks passed.
- `uv run pytest -q`: 1246 passed, 4 deselected (baseline before the fixes: 1221 passed).
  - Two full runs each had 1 failure in `tests/test_command_provider.py`, each time in a different test (`test_unrelated_orphan_session_does_not_consume_slot`, then `test_timeout_stops_launcher_work_before_queued_command[reparented-session]`). No fix touches that module or its code. The file passed on its own every time (4 runs), and the final full run passed with no failures. These look like timing-dependent flaky tests under machine load, not regressions.

## Fixed Issues

### CR-01: A cache or manifest write failure stops the sync and loses earlier output lines (SRC-003)

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/sources.py`, `tests/test_cli_sync.py`, `tests/test_gdrive.py`
**Commits:** 09948d8, 71d1456 (follow-up)
**Applied fix:**
- New helper `_record` runs `record_entry` for folder and Drive sources. If the write fails with `OSError`, `sqlite3.Error`, `ManifestError` or `UnicodeError`, that file gets an `error` line, its row is marked `error` (best effort), and the sync goes on. The exit code is 1.
- `_remove_missing` now deletes the cache copy before it marks the row `removed`. If either step fails, the file gets an `error` line and the row stays, so the next sync tries again.
- The stale-copy delete after `COMMIT` (a Drive suffix rename) no longer raises. The row is already committed, so an `error` line there would lose its real status line for good. If that delete fails, an unreferenced old copy stays in the cache.
- Folder names that are not valid UTF-8 (Linux surrogate escapes) become `\xNN` text in `walk_folder` (`safe_name`). The key, the cache name, SQLite and stdout all get valid UTF-8.
- Follow-up (71d1456): the `_mark_error` call after a read failure (folder and Drive) no longer aborts the sync if the manifest fails. `sync()` now has a per-source backstop. An `OSError`, `sqlite3.Error`, `ManifestError` or `UnicodeError` anywhere else in one source (for example the first query in `_remove_missing`) becomes `source <name>: <reason>`. The lines gathered so far are kept, and the other sources still sync.
- Not changed: an `open_manifest` failure in `sync()`. It happens before any line exists, so no output is lost, and `cli.main` already reports `sqlite3.Error`, `OSError` and `ManifestError` as one error line.

**Tests:** a write failure for one of three folder files; a cache-delete failure on removal, then a retry; a name that is not UTF-8 (faked `os.scandir`, because APFS refuses such names); a write failure for one Drive file; a failed stale-copy delete after a Drive rename; a failing `_mark_error` after a read error; a failing `_remove_missing` in one of two sources.

**Why human verification:** this is error-handling logic. One edge case remains: a valid UTF-8 name that literally contains `\xNN` text gets the same key as a non-UTF-8 name with that byte.

### CR-02: A source name equal to a credential value is printed in config load errors

**Status:** fixed
**Files modified:** `src/mnv/config.py`, `tests/test_sources_config.py`
**Commit:** 00164bf
**Applied fix:** `_file_sources` now refuses a source name that contains a credential value, the same way the env-override path does. It raises `invalid source name <redacted>`, so the name never reaches a later `sources.<name>` message.
**Tests:** the three cases from the review: not a mapping, invalid type, invalid value.

### WR-01: Drive transport errors outside `HttpError`, `GoogleAuthError` and `OSError` crash the sync with a traceback

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/gdrive.py`, `tests/test_gdrive.py`
**Commit:** 44a8a52
**Applied fix:**
- `_call_errors()` now returns `googleapiclient.errors.Error`, `GoogleAuthError`, `httplib2.HttpLib2Error` and `OSError`.
- `open_drive` loads this tuple inside its `ImportError`-guarded block, so a base install still reports the missing extra.
- `build(...)` failures now become `DriveError("cannot open the Drive client")`.
- The `fake_drive` fixture now provides a fake `httplib2` module and a fake `googleapiclient.errors.Error` (the fake `HttpError` is a subclass of it). `httplib2` was added to `GOOGLE_MODULES`, so the missing-extra test blocks it too.

**Tests:** a transport error and a non-`HttpError` client error from downloads; a transport error from `list`; a failing `build`.

**Why human verification:** the `gdrive` extra is not installed here, so the real class names (`googleapiclient.errors.Error`, `httplib2.HttpLib2Error`) were checked against their public APIs, not by running them.

### WR-02: An `unchanged` file never gets its missing cache copy back

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/sources.py`, `tests/test_cli_sync.py`
**Commit:** 928032c
**Applied fix:** the `unchanged` branch of `record_entry` writes the copy again when the cache file is missing. The line stays `unchanged`.
**Tests:** sync, delete the cache copy, sync again. The line is `unchanged` and the copy is back.

### WR-03: A folder source at or inside `data_dir` syncs the cache into itself on every run

**Status:** fixed
**Files modified:** `src/mnv/sources.py`, `tests/test_cli_sync.py`
**Commits:** 889098d, 5db97e9 (follow-up)
**Applied fix:** `_sync_folder` refuses a source whose resolved path is `data_dir` or lies inside it. The error is `source <name>: folder <path> lies inside data_dir`, and nothing is synced. The existing test for the opposite case (`data_dir` inside a source) still passes. Follow-up (5db97e9): the new `resolve()` call raised `RuntimeError` on a symlink loop (Python 3.11 and 3.12), which gave a traceback. Such a path now gives the old error, `folder <path> is not a readable directory`.
**Tests:** `path` set to `.mnv`, `.mnv/cache` and `./.mnv/../.mnv`, each synced twice; a source `path` that is a symlink to itself.

### WR-04: A Drive name that holds `/` loses everything before the `/` in its meeting id

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/manifest.py`, `src/mnv/sources.py`, `tests/test_manifest.py`, `tests/test_gdrive.py`
**Commit:** a3113d8
**Applied fix:**
- New `manifest.name_suffix(name)` treats the whole name as one name. It matches `PurePosixPath(name).suffix` on Python 3.12 for names without `/`. A dot followed later by `/` starts no suffix, so a suffix never holds `/`.
- `meeting_slug`, `accepted` and the Drive cache suffix now use it.

**Tests:** `2026/11 sync.vtt` gives `2026-11-sync`; `v1.0/notes` gives `v1-0-notes`; `a.` and `.hidden` behave as before; two Drive files `2026/11 sync.vtt` and `2025/11 sync.vtt` get their own ids.

**Why human verification:** the slug rule is shared by folder sync, Drive sync and `mnv add`.

### WR-05: `mnv sync --source a` fails when a different source is incomplete

**Status:** fixed
**Files modified:** `src/mnv/config.py`, `src/mnv/cli.py`, `tests/test_cli_sync.py`
**Commit:** 90b0f67
**Applied fix:** `Config.validate_sources(names=None)` checks only the named sources. `_run_sync` passes `[args.source]` when `--source` is given. A plain `mnv sync` and `mnv config check` still check every source.
**Tests:** `--source a` succeeds while source `b` has no `path`; a plain `mnv sync` still reports `missing required key sources.b.path`.

### WR-06: A failed commit can leave a cache copy that does not match the manifest

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/sources.py`, `tests/test_cli_sync.py`
**Commit:** 32ed40f
**Applied fix:** this differs from the review's suggestion.
- The review suggested a staged name, moved into place with `os.replace` after `COMMIT`. If that move failed after `COMMIT`, the row would hold the new SHA-256 while the cache kept the old bytes. Every later sync would then say `unchanged` and never repair the copy.
- Instead, every fallible step still happens before `COMMIT`. When a `changed` file keeps its cache name, `record_entry` first reads the committed copy. If anything fails before the commit ends, it writes those old bytes back.
- If that restore also fails, the next sync sees a SHA-256 mismatch and rewrites the copy. One case is not covered: the source file is reverted to its old content before that sync.

**Tests:** `record_entry` with a connection proxy whose `COMMIT` fails. The cache still holds the committed bytes, and the row keeps the old SHA-256.

### WR-07: `mnv config check` exits 0 when a Drive source's `credentials_env` variable is unset

**Status:** fixed
**Files modified:** `src/mnv/config.py`, `src/mnv/cli.py`, `tests/test_sources_config.py`
**Commit:** b5c8449
**Applied fix:** `Config.missing_environment` now returns `(config path, variable)` pairs for model roles and for each source's `*_env` options. `mnv config check` prints `sources.<name> requires environment variable <NAME>` (the name is redacted as for models) and exits 1. Existing model messages are unchanged.
**Tests:** a `gdrive` source with `credentials_env: DRIVE_KEY_UNSET` makes `config check` print that line and exit 1.

---

_Fixed: 2026-12-13T22:10:36Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_

## Info findings (handled by the code-review step)

- **IN-01: declined.** Re-running `mnv add f` without `--format` stores no format, so the reader is detected again. This is the reader-choice rule in SRC-005 of the sources spec: the reader is detected "unless a source `format` field or `mnv add --format` names one". Each `mnv add` states its own reader choice, so the last command wins. The reader choice itself is checked once #76 (readers) lands, as the ticket's carried-over acceptance says.
- **IN-02: fixed** in `6325ffc`. `format_line` now replaces U+2028 and U+2029 with a space, like `mnv semantic`. New test `test_sync_unicode_line_separators_in_names` failed before the fix.
- **IN-03: fixed** in `d4e31f7`. The pattern is now `mnv.gdrive.DRIVE_ID`, and `mnv.config` imports it. `mnv.gdrive` loads no Google module at import time; `test_importing_cli_loads_no_google_module` guards that. Existing folder-id tests in `tests/test_sources_config.py` and `tests/test_gdrive.py` cover both uses.

Gates after these two commits: `uv run pytest -q` gave 1247 passed, 4 deselected. `uv run ruff check .`: All checks passed.

## Iteration 2 (re-review findings)

The iteration-2 re-review confirmed the iteration-1 fixes and found two Warnings and one Info item. Their numbers below are from that re-review.

- **WR-01 (regression from the iteration-1 WR-03 fix): fixed** in `e39d178`. Only a folder source that is `data_dir`, its `cache` folder, or a folder inside the cache is refused. A folder beside the cache, such as `data_dir: meetings` with `path: meetings/raw`, syncs as before. New test `test_sync_reads_a_source_folder_beside_the_cache_in_the_data_dir` failed before the fix. The refusal test also covers `.mnv/cache/team` now.
- **WR-02 (`mnv add` on a path that is not valid UTF-8): fixed** in `7400c23`. The path is resolved and checked before any file access, and it is refused with one error line (`<path>: the path is not valid UTF-8`). New test `test_add_refuses_a_path_that_is_not_utf8` crashed with `UnicodeEncodeError` before the fix. `resolve()` now runs before `lstat`, so a symlink loop (RuntimeError on Python 3.11 and 3.12) is caught as `not a regular file`. The existing refusal test now covers a looping link.
- **IN-01 (Linux only: a literal `\xNN` name and a non-UTF-8 name share one key): declined.** It needs two files in one folder on Linux: one name with a byte that is not UTF-8, and one name that holds the same byte as literal `\xNN` text. The fix report for CR-01 already names this edge. A lossless encoding would change the key of every name that holds a backslash. That is a behaviour change beyond this review, so it belongs in a new ticket if it matters.

Gates after iteration 2: `uv run pytest -q` gave 1250 passed, 4 deselected. `uv run ruff check .`: All checks passed.

## Iteration 3 (final re-review)

The iteration-3 re-review confirmed both iteration-2 fixes and found one Warning, older than iteration 2. Its number below is from that re-review.

- **WR-01 (the cache can still be synced into itself through a link or a case change): fixed** in `9a13d09`. The data folder and cache folder are now compared by file identity (`os.path.samefile`), not by path text. This applies to the refusal of a source folder and to the folders `walk_folder` skips, which now include the cache folder. Two new tests use links, so they run on every OS. Both failed before the fix: `test_sync_refuses_a_source_folder_that_is_the_cache_through_a_link` and `test_sync_never_enters_the_cache_through_a_linked_folder`. A manual run on macOS, whose disk ignores letter case, confirmed both case-difference scenarios from the review. With `data_dir: Data`, the folder `data/` on disk and `path: .`, three syncs gave `new`, `unchanged`, `unchanged`, with one cache file. `path: .MNV/cache` is refused.

The --auto loop's limit of 3 review passes was reached with this fix. It was applied after the last pass. It was checked by the new tests, the manual run and the full gates.

Final gates: `uv run pytest -q` gave 1252 passed, 4 deselected. `uv run ruff check .`: All checks passed.

## Final disposition

| Finding | Result |
|---|---|
| Iter 1: CR-01, CR-02, WR-01 to WR-07 | fixed (fixer agent) |
| Iter 1: IN-01 | declined (SRC-005 reader-choice rule: each `mnv add` states its own reader) |
| Iter 1: IN-02, IN-03 | fixed (`6325ffc`, `d4e31f7`) |
| Iter 2: WR-01, WR-02 | fixed (`e39d178`, `7400c23`) |
| Iter 2: IN-01 | declined (rare Linux-only key overlap; a lossless encoding changes keys and needs a new ticket) |
| Iter 3: WR-01 | fixed (`9a13d09`) |

No finding is left open.
