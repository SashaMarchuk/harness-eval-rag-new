---
phase: 36-sources-and-the-manifest
reviewed: 2026-12-13T22:32:38Z
depth: standard
iteration: 3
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
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 36: Code Review Report (iteration 3)

**Reviewed:** 2026-12-13T22:32:38Z
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

This is the last re-review of the `--auto` fix loop. It checks the iteration-2 fixes:
- `e39d178`: the folder-source refusal is narrowed to `data_dir`, its cache folder, or a folder inside the cache.
- `7400c23`: `mnv add` refuses a path that is not valid UTF-8, and `resolve()` now runs before `lstat`.

This round re-read `src/mnv/sources.py`, `src/mnv/upload.py` and `src/mnv/manifest.py` in full. It also re-read the `mnv sync` and `mnv add` paths in `src/mnv/cli.py`, the two fix diffs and their tests, and the fix report. Requirements checked: SRC-001 to SRC-004 in `openspec/changes/add-providers-and-readers/specs/sources/spec.md`.

**Both iteration-2 fixes are correct and add no regression.**
- `e39d178`: data_dir holds only `manifest.sqlite` (with its WAL files) and `cache/`. So the narrowed rule covers every folder through which a sync could reach its own output by path. Reproduced in a scratch folder: `data_dir: .` with `path: raw` syncs as `new`, then `unchanged`; `data_dir: .` with `path: .` is refused.
- `7400c23`: traced for Python 3.11, 3.12 and 3.13.
  - On 3.11 and 3.12, `resolve()` raises `RuntimeError` on a symlink loop, and the fix catches it.
  - On 3.13 it does not raise, and `lstat` then refuses the link.
  - Non-strict `resolve()` swallows other `OSError`s. A missing file still reaches the `lstat` refusal.
  - The resolved key keeps the final component of `path`, because a final-component symlink is refused. So `path.name` is valid UTF-8 whenever the key is.
  - The checks now run in a new order, so a bad path is reported before a bad `--source`. That still gives one error line and exit 1.

The declined items stay declined. Their reasons hold.

**One Warning remains (WR-01).** It is not a regression from iteration 2: `5db97e9` compared paths the same way. The data-folder guards compare resolved path strings, not file identity. On macOS (case-insensitive by default), a case difference gets past both guards. So does a symlinked cache folder. The cache is then synced into itself, and a new file appears on every run.

`necessity-review.md` was read. No finding is a necessity finding.

Gates: `uv run pytest` on the seven phase test files plus `tests/test_no_local_paths.py` (166 passed). `uv run ruff check .` is clean.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: The data-folder guards compare path strings, so a case or symlink alias syncs the cache into itself

**File:** `src/mnv/sources.py:118`, `src/mnv/sources.py:330-331`
**Issue:** Both guards against syncing the cache into itself compare `Path.resolve()` results as strings:
- `walk_folder` line 118: `Path(entry.path).resolve() == exclude`.
- `_sync_folder` lines 330-331: `root in (data, cache) or cache in root.parents`. Here `cache` is `data / "cache"`, which is never resolved.

`resolve()` does not fix the letter case on macOS APFS, which is case-insensitive by default. It also cannot see that two different strings name one folder. The guarded state then still occurs. The sync reads its own cache copies as new source files, under new keys and new meeting ids, on every run. This breaks SRC-003: the sync is no longer stable, and unchanged files are not just skipped.

Reproduced on macOS with `mnv sync` in a scratch folder, three runs each:
```
# 1) Case mismatch only. A folder data/ exists; mnv.yaml:
#    data_dir: Data / sources: team: {type: folder, path: .}
run 1: new team a.txt a
run 2: unchanged team a.txt a / new team data/cache/team/18b7cb099a9ea3f5.txt 18b7cb099a9ea3f5
run 3: ... / new team data/cache/team/fde54c399b88ba8f.txt fde54c399b88ba8f      (exit 0 each time)

# 2) The refusal is bypassed by case: data_dir: .mnv / path: .MNV/cache
run 1: new team x/a.txt a
run 2: new team team/293c5cc26a9b96ba.txt 293c5cc26a9b96ba ...                   (not refused)

# 3) A symlinked cache folder: .mnv/cache -> ../big ; data_dir: .mnv / path: big
run 2: new team team/c60baa4a391f22e9.txt ...
run 3: new team team/35068d1c82c296a8.txt ...                                    (exit 0)
```
Case 1 needs only a letter-case difference between `data_dir` and the folder on disk. macOS hides that difference from the user. Case 3 also breaks the module's promise that "a sync never writes inside a source folder" (`sources.py:5`).

**Fix:** Compare by file identity, not by path string. Treat an `OSError` as "not the same folder":
```python
def _same(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False

# walk_folder, line 118
if exclude is not None and _same(Path(entry.path), exclude):

# _sync_folder, lines 330-331
cache = data / "cache"
if _same(root, data) or any(_same(p, cache) for p in (root, *root.parents)):
```
For a cache symlinked into a subfolder of a source, `walk_folder` should also skip the cache folder, not only `data`. For example, pass both folders as `exclude`.

This patch was tried on a scratch copy of `src/mnv`, not in the worktree. All three layouts above are then refused or skipped. `data_dir: Data` with `path: .` now gives `new`, then `unchanged`, with `data/` skipped. The copied `tests/test_cli_sync.py` and `tests/test_cli_add.py` still pass (57 passed).

Add tests, using the existing `test_sync_refuses_a_source_folder_inside_the_data_dir` pattern:
- a source `path` that reaches the cache through a symlink;
- a symlinked `<data_dir>/cache` under the source.

Each must sync twice with no new cache file. A case-mismatch test works only on a case-insensitive file system. Skip it on others with a probe, not a platform check.

---

_Reviewed: 2026-12-13T22:32:38Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
_Iteration: 3_
