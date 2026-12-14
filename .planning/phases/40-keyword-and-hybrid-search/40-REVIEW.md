---
phase: 40-keyword-and-hybrid-search
reviewed: 2026-12-14T17:03:41Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/find.py
  - src/mnv/show.py
  - tests/conftest.py
  - tests/test_cli_find.py
  - tests/test_cli_semantic.py
  - tests/test_cli_show.py
  - tests/test_config_docs.py
  - tests/test_find.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
  necessity: 0
status: issues_found
---

# Phase 40: Code Review Report

**Reviewed:** 2026-12-14T17:03:41Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

This is re-review iteration 2. It checks three fix commits made after the first review (commit 1adc3aa):
- b95deb9 (CR-01): by default, skip a configured collection that has no store.
- 981ecdc (WR-01): check every store before any embedder loads.
- 25a1d4b (IN-01, IN-04, IN-06): the hint text, the symlink label and the README key test.

Since 1adc3aa, these files changed: `src/mnv/cli.py` (one comment), `src/mnv/find.py`, `tests/conftest.py`, `tests/test_cli_find.py`, `tests/test_cli_show.py` and `tests/test_config_docs.py`. These files did not change: `README.md`, `src/mnv/show.py`, `tests/test_cli_semantic.py` and `tests/test_find.py`. I re-read them only where the fixes touch them.

The three fixes do what they claim:
- **CR-01:** A configured collection with no meetings no longer breaks default `mnv find` or `mnv show`. The sort order of the name no longer matters. The `empty_collection` fixture covers `alpha` (sorts first) and `zz` (sorts last) with a real `mnv build`.
- **WR-01:** `find()` now opens every store and checks its format inside one `ExitStack` before it loads any embedder. If a later store fails to open, the stack closes the earlier connections. The connections are read-only, on different files, and `resolve_stores` removes repeated names, so holding several open at once is safe (`src/mnv/store.py:73-79`).
- **IN-01, IN-04, IN-06:** These are correct. `os.path.abspath` keeps the name of a symlink, and the README test now loops over `DUPLICATE_KEYS`.

`uv run pytest` passes on the six related test files (96 tests), and `uv run ruff check .` passes.

One new problem comes from the CR-01 fix itself, which follows the previous review's own recommendation. The default mode now skips every configured collection without a store, not only an empty one. So a collection that has meetings but was never built, or whose store was deleted, disappears from default results. Nothing tells the user. This is WR-01 below. Fixing it needs an operator decision, because each option adds new behaviour.

The declined findings (old IN-02, IN-03 and IN-05) are not raised again. The code they refer to did not change.

Scratch experiments ran as a temporary test file in `tests/`, because they needed the `two_collections` fixture. I deleted the file afterwards. `git status` shows no source change.

## Warnings

### WR-01: Default `mnv find` and `mnv show` silently drop a collection whose store is not built

**File:** `src/mnv/find.py:154-161`, `src/mnv/cli.py:224`, `src/mnv/cli.py:271`
**Issue:** The skip at `find.py:158` asks only whether `layers.duckdb` exists. It cannot tell an empty collection from one that has meetings but no store. Both are now skipped without a message, and the command exits 0. I reproduced two cases from the `two_collections` fixture:

1. **Synced but not built.** I added a collection `ops` with a rule `folder: "ops/"` and a file `ops/2026-02-01 ops budget.txt` ("The ops budget doubled."). Then I ran `mnv sync` but not `mnv build`. `mnv find budget` exited 0 with empty stderr. The results came only from `eng` and `finance`, and the ops meeting was missing. Before b95deb9, this case gave one error line with a `mnv build` hint.
2. **Store deleted.** I deleted `index/finance/layers.duckdb`. `mnv find budget` exited 0 with empty stderr, and every result came from `eng`. The only meeting about the budget is in `finance`, so the user gets wrong results that look complete. `mnv show 2026-01-07-budget-review` now says `unknown meeting id`, not that a store is missing.

`40-CONTEXT.md` (Claude's Discretion, line 70) treats "a configured collection whose store is not built yet" as an error case. It asks for one stderr line, exit code 1 and a `mnv build` hint. The CR-01 fix keeps that only for a collection named with `--collection`. The commit also changed `test_collection_errors[store-not-built]` to pass `--collection finance` (`tests/test_cli_find.py:473-476`). So no test pins what the default mode does with a missing store that should exist.

Related details:
- The help texts still say `(default: every collection)` (`cli.py:224`, `cli.py:271`). In fact the default is every collection that has a store.
- `mnv find x --collection <empty>` still says `run mnv ingest or mnv build first` (`find.py:318-320`). For an empty collection, `mnv build` already succeeded and cannot help.

**Fix:** This needs an operator decision, because each option is new behaviour.
- **Option A (preferred; changes `src/mnv/build.py`, outside this phase's files):** `mnv build` writes an empty format-2 store for a collection with no meetings, where it now prints `<name>: no meetings` (`src/mnv/build.py:329-330`). Then remove the default skip, so a missing store is an error again, as CONTEXT line 70 expects.
- **Option B (inside this phase's files):** Keep the skip, but print one stderr line for each skipped collection and still exit 0. This is like the D-16 note. For example:

```python
# find.py, resolve_stores (default mode)
built, skipped = [], []
for ref in refs:
    (built if (ref.store_dir / STORE_FILE).is_file() else skipped).append(ref)
if not built:
    raise StoreError(f"no collection store under {base.as_posix()}; run mnv build first")
return built, skipped  # the caller prints:
# mnv: collection <name> has no store at <path>; skipped
```

With either option, add a default-mode test for a collection that has routed meetings but no store. Also update the two help texts.

## Info

### IN-01: Embedder checks for later stores still run after earlier stores have embedded the query

**File:** `src/mnv/find.py:353-357`
**Issue:** The WR-01 fix moved only the presence and format checks before embedding. `open_store_embedder` (`src/mnv/semantic.py:80-107`) still runs other checks one store at a time, after earlier stores have embedded the query: `read_stored_embedder` ("unknown embedder in store") and, for `openai`, `openai_store_dimension` and the provider probe. I reproduced this with hash stores. I changed `finance`'s `store_info.embedder` to `bogus`, and a spy recorded `['budget']` embedded for `eng` before `mnv: error: unknown embedder in store`. I did not test an `openai` store. From the code, an `openai` first store would send the query to the provider before a later store fails. The probe itself sends only `"dimension probe"` (`src/mnv/openai_embeddings.py:26`), not the query.

This is Info because normal use rarely gets here. `mnv build` checks every existing store's identity against one embedder and stops on a mismatch (`src/mnv/build.py:179-181`, `src/mnv/build.py:207-210`). So mixed embedders need a store copied in or edited by hand. The remaining cause is a provider probe for a later store that fails for a short time.
**Fix:** Load every backend first, then embed. For example, enter `open_store_embedder(conn, role=role)` for every connection in the same `ExitStack`, then loop to embed and rank. Then extend `test_every_store_is_checked_before_any_embedder` with a case where `store_info.embedder` is `bogus`, and assert that nothing was embedded.

### IN-02: If every configured collection is empty, `mnv find` fails after a successful build and gives a hint that cannot help

**File:** `src/mnv/find.py:159-160`
**Issue:** Take a new project where every synced file is still held for review. `mnv build` exits 0 and prints `<name>: no meetings` for each collection. Then `mnv find x` exits 1 with `no collection store under index; run mnv build first`. Running `mnv build` again changes nothing. This is the CR-01 problem in the case where every collection is empty. The spec does not cover it, so this is Info.
**Fix:** Option A of WR-01 solves this too. Otherwise, name the real cause in the hint, for example `no collection store under index; run mnv build, or check mnv review for held files`.

### IN-03: Formatting and a stale comment in the new code

**File:** `src/mnv/find.py:153`, `src/mnv/cli.py:620`, `tests/test_cli_find.py:192-205`, `tests/test_cli_find.py:185-186`
**Issue:**
- `find.py:153` is 116 characters long, and the comment at `cli.py:620` is 104. `pyproject.toml` sets `line-length = 100`. The ruff rule E501 is not on, and `cli.py` already had over-long lines (569, 671), so CI does not catch this.
- `test_store_label_keeps_symlink_name` has three blank lines before it and one after it. The rest of the file uses two.
- The comment at `tests/test_cli_find.py:185-186` still says that the label comes "from the resolved path". Since IN-04, it comes from `os.path.abspath`, which does not follow links.
**Fix:** Wrap the `ConfigError` message across two string literals, and shorten the comment at `cli.py:620`. Use two blank lines around the new test. Change the comment to "the label comes from the absolute path, not from the argument text".

---

_Reviewed: 2026-12-14T17:03:41Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
