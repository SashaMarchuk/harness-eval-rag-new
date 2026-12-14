---
phase: 40-keyword-and-hybrid-search
reviewed: 2026-12-14T16:47:30Z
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
  critical: 1
  warning: 1
  info: 6
  total: 8
  necessity: 1
status: issues_found
---

# Phase 40: Code Review Report

**Reviewed:** 2026-12-14T16:47:30Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

I reviewed `mnv find` (SEM-002 to SEM-004), `mnv show` (SEM-005), the SEM-001 no-windows test and the README configuration rows (CFG-001). I checked the code against the delta spec `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` and the operator decisions OQ-2 to OQ-6 (D-12 to D-16 in `40-CONTEXT.md`).

The core ranking is correct:
- The BM25 SQL matches a Python reference, with statistics per item type.
- The RRF arithmetic and the top-50 lists are correct.
- Every filter runs before the lists are cut, and dates are always stored as `date.isoformat()`, so the text date comparison is sound.
- `--to` includes the end date (OQ-5), and `--speaker` folds accents and ignores case (OQ-4).
- The "no items of type" line follows OQ-6.

`uv run pytest` passes on the five related test files (89 tests), and `ruff` is clean.

The main defect is in how stores are chosen. It reproduces with a real `mnv sync` and `mnv build`. If one configured collection has no meetings, `mnv build` exits 0 and writes no store for it. After that, `mnv find` with no store option always fails. `mnv show` with no store option fails whenever the empty collection's name sorts before the collection that holds the meeting.

## Critical Issues

### CR-01: A configured collection with no meetings breaks default `mnv find` and `mnv show`

**File:** `src/mnv/find.py:140-145`, `src/mnv/find.py:300-304`, `src/mnv/show.py:32-33`
**Issue:** With no store option, `resolve_stores` returns every configured collection. `open_find_store` then raises `StoreError` for any collection whose `layers.duckdb` does not exist. But `mnv build` never creates a store for a collection with no routed meetings. It prints `<name>: no meetings` and returns (`src/mnv/build.py:329-330`). This happens in normal use, for example when every file of a new collection is still held for review.

Reproduced in a scratch project. The configuration has `eng` and `finance`, and only an `eng/` file exists:

```
$ mnv build            # exit 0
saved: index/eng/layers.duckdb
finance: no meetings
$ mnv find deploy      # exit 1
mnv: error: layer store missing at index/finance/layers.duckdb; run mnv ingest or mnv build first
```

The error hint tells the user to run `mnv build`. That cannot fix the problem, because the build already succeeded. Only `--collection eng` works around it.

`mnv show` fails the same way, but only when the empty collection sorts first. `show_meeting` returns at the first store that holds the id. With `finance` empty, `mnv show 2026-01-05-eng-standup` succeeded. After an `alpha: {}` collection was added, the same command failed with `layer store missing at index/alpha/layers.duckdb` and exit code 1. So D-13 / OQ-3 (`mnv show` reads every configured collection) works or fails depending on collection names.

`40-CONTEXT.md` line 70 leaves the error wording for a store that is "not built yet" to the implementer, with a hint to run `mnv build`. That premise does not hold for an empty collection, so the default path of SEM-004 "One collection" and of D-13 breaks after a successful build. `test_collection_errors[store-not-built]` (`tests/test_cli_find.py:462-464, 484`) pins the error only for a store deleted by hand. No test covers an empty collection.

**Fix:** The preferred fix stays inside this phase's files. In default mode, skip a configured collection that has no store. Keep the error when the user names the collection with `--collection`, or when no configured store exists at all.

```python
# find.py, resolve_stores
base = config.index_dir if index_dir is None else index_dir
refs = [StoreRef(name, base / name) for name in names]
if collections:
    return refs  # named explicitly: a missing store stays an error
built = [ref for ref in refs if (ref.store_dir / STORE_FILE).is_file()]
if not built:
    raise StoreError(f"no collection store under {base.as_posix()}; run mnv build first")
return built
```

Then add tests for these cases:
- `find` and `show` with a configured but empty collection whose name sorts first.
- `find` and `show` with a configured but empty collection whose name sorts last.

Change `store-not-built` to expect an error only when `--collection finance` is given.

The other way to fix it is to have `mnv build` write an empty format-2 store for a collection with no meetings (`src/mnv/build.py:329`). That change is outside this phase's file scope.

## Warnings

### WR-01: `find` embeds the query for earlier stores before it validates later ones

**File:** `src/mnv/find.py:333-338`
**Issue:** `find()` opens each store, loads its embedder and embeds the query one store at a time. A later store that is missing or has an old format is found only after the earlier stores have embedded the query. For an `openai` store, that means a provider request: the query text leaves the machine and costs a call, and then the command still exits 1.

I reproduced this with a spy on `open_store_embedder` and the stores `eng` (built) and `zz` (missing). The call list showed `embed calls before failure: ['embedded']`, then the `layer store missing at index/zz/layers.duckdb` error.

The unbuilt-types path in `_run_find` (`src/mnv/cli.py:620-623`) already checks every store before it does any work. The built-types path does not.
**Fix:** Open and check every store before any embedder is loaded. Then rank the stores.

```python
def find(stores, query, filters, limit, *, role):
    terms = keyword_tokens(query)
    conns = []
    try:
        for ref in stores:
            conns.append((ref, open_find_store(ref)))  # every format and presence check first
        hits = []
        for ref, conn in conns:
            with open_store_embedder(conn, role=role) as backend:
                query_vector = backend.embed_query(query)
            ...
    finally:
        for _, conn in conns:
            conn.close()
```

Alternatively, run a check pass with `closing(open_find_store(ref))` over all stores first, as the unbuilt-only branch already does. Add a test with a good store, then an old-format store, and assert that no embedder was loaded.

## Info

### IN-01: The "no collections configured" hint points to a command that also fails

**File:** `src/mnv/find.py:143`
**Issue:** In a project that used only `mnv ingest` and has no collections, `mnv find status` says `no collections configured; run mnv build or pass --store DIR`. But `mnv build` then fails with `mnv: error: no collections configured`, which I reproduced. The `mnv build` part of the hint cannot help.
**Fix:** Change the hint to name the real fixes: `no collections configured; add collections to the configuration or pass --store DIR`.

### IN-02: `--index-dir` is silently ignored with `--store`

**File:** `src/mnv/cli.py:226-231`, `src/mnv/cli.py:273-278`, `src/mnv/find.py:133-134`
**Issue:** `--index-dir` is not in the exclusive group with `--store`. With both options, `resolve_stores` drops `index_dir` without a message. `mnv find status --store index --index-dir /nonexistent` exited 0. A user who expects `--index-dir` to take effect gets results from another place.
**Fix:** Raise a usage error when both options are given, for example `find_parser.error("--index-dir needs no --store")`. You can also put `--index-dir` in a group with `--store`. Add a usage-error test case.

### IN-03: A `--speaker` value with padding silently matches nothing

**File:** `src/mnv/cli.py:337-338`, `src/mnv/find.py:263-266`
**Issue:** The blank check uses `.strip()`, but the value is not stripped. So `--speaker " Anna"` passes the check, matches no speaker and exits 0 with no output, which I reproduced. OQ-4 asks for an exact name, so this follows the decision. A pasted name with an extra space still looks like "no results".
**Fix:** Optional: compare `fold(name.strip()).lower()`. Otherwise, write in the help text that the name must match exactly.

### IN-04: The label of a `--store` symlink is the target folder's name

**File:** `src/mnv/find.py:115-117`
**Issue:** `path.resolve().name` follows symlinks. If `index` is a symlink to `stores/v3`, the collection field is `v3`, not the base name `index` that OQ-2 / D-12 name. `resolve()` is there so that `.` and `./custom/` give the folder name, which is tested (`tests/test_cli_find.py:179-191`).
**Fix:** Use `Path(os.path.abspath(path)).name`. It normalizes `.`, `..` and trailing slashes without following symlinks.

### IN-05: Impossible-state guard: the `score > 0` filter on BM25 scores

**File:** `src/mnv/find.py:206`, `src/mnv/find.py:218`
**Category:** necessity
**Issue:** `bm25_scores` returns only items that match at least one query term (`_BM25_SQL` inner joins `terms` with `df`). Every part of the sum is positive:
- `ln(1 + (n - df + 0.5) / (df + 0.5))` is greater than 0, because `df <= n`.
- `tf >= 1`, because `term_rows` builds tf from a `Counter` (`src/mnv/terms.py:30-31`).
- The length part is non-negative.

So the `score > 0` filter and the `bm25.get(...) > 0` test never exclude an item from this caller. The guard matters only for direct callers of `hits_for_store` that pass non-positive scores, and today those are tests only. That rests on judgment, so this is Info.
**Fix:** Keep it as defense if you want, but state the invariant in the docstring. Or drop the filter and use `item_id in bm25` for `keyword_matched`.

### IN-06: The README table test hard-codes the `duplicates.*` keys

**File:** `tests/test_config_docs.py:76-80`
**Issue:** The new rows for `layers.*`, `routing.rules[].*` and the conditions and actions are built from loader constants. The three `duplicates.*` rows are written by hand, but `DUPLICATE_KEYS` exists (`src/mnv/config.py:45`). If the loader adds a fourth key that the README does not list, this test still passes, and CFG-001 "One reference table" would not hold.
**Fix:** Loop over `DUPLICATE_KEYS` and read each default from `DuplicateSettings()`:

```python
for name in DUPLICATE_KEYS:
    value = getattr(duplicates, name)
    expected[f"duplicates.{name}", "Any"] = (
        f"`[{', '.join(value)}]`" if isinstance(value, tuple) else f"`{value}`"
    )
```

---

_Reviewed: 2026-12-14T16:47:30Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
