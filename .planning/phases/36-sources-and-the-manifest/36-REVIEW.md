---
phase: 36-sources-and-the-manifest
reviewed: 2026-12-13T21:50:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - README.md
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/gdrive.py
  - src/mnv/manifest.py
  - src/mnv/sources.py
  - src/mnv/upload.py
  - tests/test_cli_add.py
  - tests/test_cli_sync.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_gdrive.py
  - tests/test_manifest.py
  - tests/test_sources_config.py
findings:
  critical: 2
  warning: 7
  info: 3
  total: 12
  necessity: 0
status: issues_found
---

# Phase 36: Code Review Report

**Reviewed:** 2026-12-13T21:50:00Z
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

Scope: the phase delta `f3bc421..HEAD`, which is exactly the 15 listed files. Requirements checked: SRC-001 to SRC-004 in `openspec/changes/add-providers-and-readers/specs/sources/spec.md`, plus the secret rule in `specs/providers/spec.md`.

Not flagged, by ticket decision: the absolute path as the `mnv add` key, the refusal of a configured `--source`, the unchecked `--format`, folder keys that are relative paths (so a folder rename gives a new id), and the pending #76 checks.

The main problems:

- **CR-01:** One failing cache write or manifest write stops the whole sync. It also throws away the output lines of files already committed. This breaks SRC-003.
- **CR-02:** A source name from the config file that equals a credential value is printed in three load-time error messages. The env-override path was fixed for this in `efaee0f`; the file path was not.

Several findings were reproduced with the real CLI in a scratch folder (outside the repo). Each finding says so where it applies.

## Critical Issues

### CR-01: A cache or manifest write failure stops the sync and loses earlier output lines (SRC-003)

**File:** `src/mnv/sources.py:281-293`, `src/mnv/sources.py:343-357`, `src/mnv/sources.py:250-251`, `src/mnv/cli.py:298-303`
**Issue:** Only the source read (`path.read_bytes`, `gdrive.fetch`) is inside a per-file `try`. `record_entry` can still raise. For example:
- `write_cache` raises `OSError` (disk full, permissions).
- `BEGIN IMMEDIATE` raises `sqlite3.OperationalError` after the 30 s busy timeout.
- `assign_meeting_id` raises `ManifestError`.

Any of these escapes `_sync_folder` or `_sync_drive` and `sync()`, so every later file and every later source is skipped. `_run_sync` never gets the `SyncResult`, so the lines of files already committed are never printed. The `unlink` in `_remove_missing` (line 251) has the same problem, and it runs after the row is already marked `removed` with `cache_path = NULL`.

Reproduced: folder `src/` with `a.txt` and `b.txt`, and `write_cache` made to raise `ENOSPC` for `b.txt`. The output is only `mnv: error: [Errno 28] No space left on device` with exit 1. The error does not name the file. The manifest already holds `a.txt` as `new`. On the next sync `a.txt` shows as `unchanged`, so its `new` line is lost for good. SRC-003 says "A failing file SHALL NOT stop the others".

A name that is not valid UTF-8 has the same effect. On Linux, `os.scandir` returns such a name with surrogate escapes, and `cache_name("caf\udce9.txt", ".txt")` raises `UnicodeEncodeError` (reproduced). That is a `ValueError`, which `cli.main` does not catch, so the user gets a traceback. Writing a `skipped` line that holds such a name to a strict UTF-8 stdout fails in the same way. macOS (APFS) names are always valid UTF-8, so this case is Linux-only.
**Fix:** Handle each file's whole write path, and keep the partial result:
```python
try:
    status, meeting_id = record_entry(conn, data_dir, ...)
except (OSError, sqlite3.Error, ManifestError, UnicodeError) as exc:
    detail = getattr(exc, "strerror", None) or "cannot record"
    result.lines.append(format_line("error", name, label, detail))
    continue
result.lines.append(format_line(status, name, label, meeting_id))
```
Do the same in `_sync_drive`. Wrap the cache `unlink` in `_remove_missing` the same way. Also catch a failure of `open_manifest` in `sync()`, or let `_run_sync` print `result.lines` gathered so far before it re-raises. Map labels that are not valid UTF-8 to a safe form (for example `label.encode("utf-8", "backslashreplace").decode()`) before they reach `cache_name`, SQLite or stdout. Add a test that makes `write_cache` fail for one of two files and asserts that the other file's line is printed and the exit code is 1.

### CR-02: A source name equal to a credential value is printed in config load errors

**File:** `src/mnv/config.py:424`, `src/mnv/config.py:406`, `src/mnv/config.py:451` (printed by `src/mnv/cli.py:206`)
**Issue:** `_file_sources` uses `_key_path` only for an invalid source name. A name that passes `SOURCE_NAME` goes into the messages as raw text:
- `sources.{name} must be a mapping`
- `{path}.type has an invalid type`
- `{path}.{key} has an invalid value`

`main()` prints `load_config` errors with an empty secret set (`_command_error(str(exc), set())`), so nothing redacts them later.

Reproduced with `api_key_env: K`, `K=sekret-value-1`, and a source named `sekret-value-1`:
```
mnv: error: sources.sekret-value-1 must be a mapping
mnv: error: sources.sekret-value-1.type has an invalid type
mnv: error: sources.sekret-value-1.path has an invalid value
```
The same name with a valid declaration is shown as `<redacted>`, because the runtime errors go through `secrets`. The spec says "A secret value SHALL NOT be written to any output ... error message". The project already protects the env-override path (`test_source_name_holding_a_credential_is_redacted`, commit `efaee0f`). Many lowercase hex or `-` tokens match `SOURCE_NAME`, so pasting a key into the wrong place is enough to leak it.
**Fix:** In `_file_sources`, refuse a source name that holds a secret, the same way the override path does:
```python
if not isinstance(name, str) or not SOURCE_NAME.fullmatch(name) or contains_credential(name, secrets):
    raise ConfigError("invalid source name " + _key_path("sources", name, secrets))
```
Or build every `sources.{name}` diagnostic with `_key_path("sources", name, secrets)`. Add file-config cases next to the existing override test: not a mapping, bad type, bad value.

## Warnings

### WR-01: Drive transport errors outside `HttpError`, `GoogleAuthError` and `OSError` crash the sync with a traceback

**File:** `src/mnv/gdrive.py:56-61`, `src/mnv/gdrive.py:93`, `src/mnv/gdrive.py:131`, `src/mnv/gdrive.py:179`
**Issue:** `_call_errors()` catches only `HttpError`, `GoogleAuthError` and `OSError`. The Drive API calls go through httplib2, a dependency of `google-api-python-client` (see `uv.lock`). Its failures, such as `httplib2.ServerNotFoundError` on a DNS failure, derive from `httplib2.HttpLib2Error(Exception)` and not from `OSError`. Other `googleapiclient.errors.Error` subclasses besides `HttpError` are not caught either.

Such a failure escapes `list_tree` or `fetch`, and `_sync_drive` and `sync()`. `cli.main` does not catch it either, so the user gets a traceback, later sources are not synced, and CR-01's line loss applies. `build()` (line 93) is also outside any `try`.

This was not run against real httplib2: the `gdrive` extra is not installed in `.venv` or in the uv cache. The basis is httplib2's public exception hierarchy. The tests cannot catch this: `tests/test_gdrive.py:119-123` defines `HttpError` and `GoogleAuthError` as plain `Exception` subclasses, and no fake raises a transport-level error.
**Fix:** Extend the caught set and wrap `build`:
```python
def _call_errors():
    import httplib2
    from google.auth.exceptions import GoogleAuthError
    from googleapiclient.errors import Error as ApiClientError
    return ApiClientError, GoogleAuthError, httplib2.HttpLib2Error, OSError
```
Put `build(...)` inside the `try` that turns errors into `DriveError("cannot open the Drive client")`. The `fake_drive` fixture in `tests/test_gdrive.py` must then also provide a fake `httplib2` module and `googleapiclient.errors.Error`, or every Drive test fails on import. Add a fake-module test that raises a non-`OSError`, non-`HttpError` transport error from `list` and from `get_media`.

### WR-02: An `unchanged` file never gets its missing cache copy back

**File:** `src/mnv/sources.py:150-162`
**Issue:** The `unchanged` branch compares only the SHA-256 in the manifest. It never checks that `data_dir / row["cache_path"]` exists. If a cache copy is deleted (by hand, a cleanup tool, or a half-restored backup), every later sync reports `unchanged`. The manifest keeps pointing at a file that is not there, and the reader step (#76) will fail on it. Reproduced: after two syncs, deleting `.mnv/cache/notes/*` and syncing again printed `unchanged` for both files, and the cache stayed empty.
**Fix:** In the `unchanged` branch, also rewrite when the copy is missing:
```python
if cache_path != target or not (data_dir / target).is_file():
    write_cache(data_dir / target, content)
    written, stale, cache_path = target, (cache_path if cache_path != target else None), target
```

### WR-03: A folder source at or inside `data_dir` syncs the cache into itself on every run

**File:** `src/mnv/sources.py:101`, `src/mnv/sources.py:261`
**Issue:** `exclude` is checked only for child folders of the source root. If `path` is `data_dir`, or a folder inside it (for example `.mnv` or `.mnv/cache`), the cache copies are accepted files with keys like `cache/self/<hash>.txt`. Each sync copies them again under new keys. Reproduced with `path: .mnv` and one `a.txt`: three syncs printed 4, 5 and 6 lines, and `.mnv/cache` grew to 3 files. The cache grows without limit, and every copy gets its own meeting id.
**Fix:** In `_sync_folder`, refuse the source when its resolved root is `data_dir` or inside it:
```python
root = Path(source.path).resolve()
data = data_dir.resolve()
if root == data or data in root.parents:
    result.errors.append(f"source {name}: folder lies inside data_dir")
    return
```
Add a test with `path` set to `data_dir`.

### WR-04: A Drive name that holds `/` loses everything before the `/` in its meeting id

**File:** `src/mnv/manifest.py:65`, `src/mnv/sources.py:331-332`
**Issue:** Drive file names can contain `/`. `meeting_slug` uses `PurePosixPath(name).stem`, which keeps only the last path part. `meeting_slug("2026/11 sync.vtt")` returns `11-sync` instead of `2026-11-sync` (reproduced). Two files such as `2026/11 sync.vtt` and `2025/11 sync.vtt` then fall into the clash suffix, and the date prefix is lost. `PurePosixPath(item.name).suffix` and `accepted(item.name, ...)` treat the name as a path in the same way.
**Fix:** Treat a Drive name as one name, not a path. Take the suffix with `name.rpartition(".")` on the full name, but only when the part after the dot holds no `/`. Strip only that suffix in `meeting_slug`. Do not use `PurePosixPath` on names that are not paths. Add a slug test with `2026/11 sync.vtt`.

### WR-05: `mnv sync --source a` fails when a different source is incomplete

**File:** `src/mnv/cli.py:297`
**Issue:** `_run_sync` calls `config.validate_sources()`, which checks every configured source. A missing `path` on source `b` makes `mnv sync --source a` fail with `missing required key sources.b.path`, even though `a` is complete and is the only source asked for. SRC-003 defines `--source NAME` as syncing that one source.
**Fix:** Validate only the sources that will be synced, for example with `config.validate_sources(names=[args.source])`. Keep the full check for a plain `mnv sync` and for `mnv config check`.

### WR-06: A failed commit can leave a cache copy that does not match the manifest

**File:** `src/mnv/sources.py:172`, `src/mnv/sources.py:196-201`
**Issue:** On a `changed` file whose cache name stays the same, `write_cache` overwrites the committed copy before the `UPDATE`/`COMMIT`. If the commit fails, the rollback restores the old SHA-256, but the cleanup skips the file (`row["cache_path"] == written`). The cache then holds new bytes under the old hash until the next sync.
**Fix:** Write to a staged name first, and `os.replace` it onto the target only after `COMMIT`.

### WR-07: `mnv config check` exits 0 when a Drive source's `credentials_env` variable is unset

**File:** `src/mnv/cli.py:251-255`, `src/mnv/config.py` (`Config.missing_environment`)
**Issue:** `missing_environment` reads `models` only. With a `gdrive` source whose `credentials_env: DRIVE_KEY_UNSET` names a variable that is not set, `mnv config check` prints the five role lines and exits 0 (reproduced). `mnv sync` then fails with `environment variable DRIVE_KEY_UNSET is not set`. The providers spec words this check in terms of roles, so this is a gap in robustness, not a broken requirement.
**Fix:** Include each source's `_env` names in the check, printed as `sources.<name> requires environment variable <NAME>`. Or document that `config check` does not check source variables.

## Info

### IN-01: Running `mnv add` again without `--format` clears the stored format

**File:** `src/mnv/sources.py:157-161`, `src/mnv/upload.py:66`
**Issue:** `mnv add f --format x` and then `mnv add f` gives `unchanged`, but `format` is set to `NULL`. This may be intended (the last command wins), but it is not documented or tested.
**Fix:** Decide the rule. Either keep the stored format when `format is None` for `origin = 'add'`, or document the reset and pin it with a test.

### IN-02: `format_line` keeps U+2028 and U+2029, but `mnv semantic` removes them

**File:** `src/mnv/sources.py:51-54` (compare `src/mnv/cli.py:340-341`)
**Issue:** `strip_control_chars` replaces C0 and C1 controls only. A file name with U+2028 or U+2029 reaches `sync`/`add` output as is. Consumers that split with `str.splitlines()` then see a broken line. `_run_semantic` already replaces these two characters.
**Fix:** Reuse the same replacement in `format_line`.

### IN-03: The Drive id pattern is defined twice

**File:** `src/mnv/config.py:30`, `src/mnv/gdrive.py:27`
**Issue:** The two `_DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+")` copies can drift apart. The check in `gdrive.py` is still needed, because child folder ids come from the network.
**Fix:** Define the pattern once (for example `gdrive.DRIVE_ID`) and import it in `config.py`. `gdrive.py` imports no Google module at load time, so this keeps the lazy-import rule.

---

_Reviewed: 2026-12-13T21:50:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
