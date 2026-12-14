---
phase: 40-keyword-and-hybrid-search
reviewed: 2026-12-14T17:28:59Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - src/mnv/build.py
  - src/mnv/find.py
  - src/mnv/show.py
  - src/mnv/cli.py
  - tests/conftest.py
  - tests/test_build.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_find.py
  - tests/test_cli_show.py
  - tests/test_gdrive.py
  - tests/test_routing_paths.py
findings:
  critical: 0
  warning: 2
  info: 5
  total: 7
  necessity: 0
status: issues_found
---

# Phase 40: Code Review Report

**Reviewed:** 2026-12-14T17:28:59Z
**Depth:** standard
**Files Reviewed:** 11
**Status:** issues_found

## Summary

This is re-review iteration 3. It checks commit 14fd928 (`git diff d0c9572 HEAD`). That commit implements the operator's "option A" for the open iteration-2 WR-01 (default `mnv find` and `mnv show` silently skipped a configured collection with no store):
- `mnv build` writes an empty store for a configured collection with no meetings.
- Default `mnv find` and `mnv show` treat a configured collection with no store file as an error. The error is one line that names the collection and says to run `mnv build`, with exit code 1.

Option A replaces phase 39 "resolution 8" on purpose. The tests that pinned resolution 8 were changed on purpose, and this review does not treat those changes as weakened tests.

`src/mnv/cli.py` did not change in this diff. I re-read it only where `_run_find` and `_run_show` call the changed code. I reviewed the test files through the diff and the regions it touches. I read SEM-004 and SEM-005 in the delta spec, and no scenario conflicts with the new missing-store error or with empty results from an empty store. Its help texts say `(default: every collection)`, and that is true again.

**The decision is implemented correctly.** I checked each part in the code and confirmed most parts with experiments:
- **Empty store on first build.** For a plan with no meetings and no store, `_apply_plan` (`build.py:329-335`) calls `_write_collection`. That function creates the schema, loops over an empty `plan.order`, then commits, checkpoints and swaps the file. The store has every table and no rows (`test_build_lifecycle.py:562-583`, `test_build.py:239`).
- **No model load for a local embedder.** `build.py:470` passes the backend class to `create_store_schema`. The class has `name` and `dimension` as class attributes, so no model is loaded. I checked this with `MNV_EMBEDDER=model2vec` and `Model2VecEmbedder.__init__` patched to raise. The build exited 0 and wrote `store_info` with the model2vec identity and dimension 256.
- **Remote (`openai`) embedder.** The store is created after one `dimension probe` request. A second build sends no request.
- **D-16.** An empty store that already exists is not written again (`build.py:331`). The test pins this with `_file_state` (`test_build_lifecycle.py:577-583`). `test_duplicates.py:538` also pins the output on the second build.
- **A store emptied by removals.** It stays as an empty store, and the next build prints only `eng: no meetings`.
- **`--collection` on an empty collection.** `mnv build --collection archive` writes the empty store.
- **Missing store in find and show.** `StoreRef.configured` (`find.py:115`) makes `open_find_store` name the collection (`find.py:314-318`). `resolve_stores` sets it for the default list and for `--collection` (`find.py:157`), but not for `--store`.
- **`show_meeting` opens every store first.** It opens and checks every store inside one `ExitStack` before it searches (`show.py:34-48`). `test_show_missing_collection_store_is_an_error` pins this: the meeting is in `eng`, which sorts before the deleted `finance` store (`test_cli_show.py:159-170`).
- **Search over an empty store.** BM25 over zero items returns no rows and causes no error, for all four built types (`test_cli_find.py:538-543`).

**Old iteration-2 IN-02 is settled.** I built a project where every synced file is held. `mnv build` exits 0 and writes an empty store for each collection. `mnv find deploy` then exits 0 with no output. `mnv find deploy --type decision` prints only the "no items of type decision" line. `mnv show <id>` says `unknown meeting id`. No step tells the user to run `mnv build` when that would not help.

**What remains:**
- The new empty-store branch has two problems:
  - On a failed write, the "no meetings" line is already on stdout (WR-01).
  - The model-free path and the remote path are not pinned by any test (WR-02).
- The Info items are consequences of option A, plus one stale reference.

The declined findings (old IN-02 `--index-dir` with `--store`, IN-03 speaker trimming, IN-05 guard) are not raised again. The code they refer to did not change.

**Checks:**
- `uv run pytest`: 2071 passed, 5 deselected (the real-model tests).
- `uv run ruff check .`: all checks passed.

**Scratch work:** I ran the experiments from a temporary test file in `tests/`, because they needed the fixtures in `conftest.py`. I deleted the file afterwards, and `git status` is clean.

**Necessity:** I read the necessity rubric. No necessity finding applies.

## Warnings

### WR-01: `_apply_plan` prints "no meetings" before the empty-store write that can fail

**File:** `src/mnv/build.py:323`, `src/mnv/build.py:329-335`
**Issue:** The docstring says: "a failed write raises StoreError and adds none". The new branch breaks that rule. It appends `<name>: no meetings` at line 330 and only then calls `_write_collection` at line 334. When the write fails, stdout still says the collection was handled, but no store exists.

I reproduced this with an `openai` embed role and a provider that returns HTTP 401. There were two empty collections, `archive` and `eng`, and every file was held. The results:
- Exit code: 1.
- stdout: `['archive: no meetings', 'eng: no meetings', 'held: 1']`.
- stderr: `mnv: error: embed embeddings: HTTP 401`, twice.
- Disk: the folders `index/archive/` and `index/eng/` exist, because `store.parent.mkdir` runs before the failure (`build.py:460`). From the code, they hold no store file: the error path deletes the temporary files (`build.py:507-509`).

The user sees a "no meetings" line for each collection. The error lines do not name a collection, so nothing ties them to those collections. The next `mnv find` fails with `collection archive has no store ...; run mnv build first`.
**Fix:** Write first. Append both lines only after the write succeeds, so a failure adds no line, as the docstring says:

```python
elif not plan.order:
    if not plan.exists:
        # An empty store, so default `mnv find` and `mnv show` can treat a missing
        # store as never built (ticket 100, option A).
        _write_collection(plan, files, embedders, config, remote_role)
        result.lines.append(f"{plan.name}: no meetings")
        result.lines.append(f"saved: {plan.store.as_posix()}")
    else:
        result.lines.append(f"{plan.name}: no meetings")
```

Add a test for this case (see WR-02).

### WR-02: No test pins the two new embedder paths of the empty-store write

**File:** `src/mnv/build.py:469-471`, `tests/test_build_lifecycle.py:562-583`
**Issue:** The commit adds a branch at line 470:
- A local embedder (`remote_role is None`) creates the schema from the backend class and loads no model.
- A remote embedder loads the provider with `embedders.get(None)`, which sends one probe.

Every test that builds an empty collection uses the `hash` embedder. Its constructor does no work, so the tests cannot tell the two paths apart. If line 470 went back to `create_store_schema(conn, embedders.get(None), remote_role)`, then from the code no test would fail. (I did not run that change.) Then a build of empty collections would load model2vec, and could download it on first use.

The remote branch and its failure path (WR-01) are not tested either. No test file that runs `build` uses an `openai` role for it (`grep -l '"build"' tests/*.py | xargs grep -n openai` finds only `conftest.py` fixtures used by ingest tests). `test_build_lifecycle.py:376` patches `Model2VecEmbedder.__init__` only for a store identity mismatch, not for an empty collection. AGENTS.md says "Every change comes with tests". The ticket names "the local-identity schema creation without a model load" as part of the change.
**Fix:** Add two tests to `tests/test_build_lifecycle.py`:
1. Set `MNV_EMBEDDER=model2vec` and patch `Model2VecEmbedder.__init__` to raise, as at line 376. Build a project whose only collection gets no meetings. Assert exit code 0 and an empty store whose `store_info.embedder` is `Model2VecEmbedder.name`.
2. Use an `openai` role with the `openai_transport` fixture (`tests/conftest.py:85-90`):
   - With one good reply: the first build sends exactly `["dimension probe"]`, and a second build sends nothing.
   - With a 401 reply: exit code 1, no store file, and (after WR-01) no `<name>: no meetings` line.

## Info

### IN-01: A first build with an `openai` embedder now needs the provider even when every collection is empty

**File:** `src/mnv/build.py:470`
**Issue:** Before option A, a build where every file was held used no provider. It now sends one probe, because a remote store identity needs the dimension that the provider returns. This follows from the decision, and the remote probe cannot be avoided in general. Two details make a failure harder to read:
- After a failed probe, `_Embedders.embedder` stays `None`. So each later empty collection sends the probe again, and the build prints the same error line again.
- The error lines do not name the collection (`mnv: error: embed embeddings: HTTP 401`). This is the same for collections with meetings, so that part is older than this change.

**Fix:** Optional. Prefix the error that `_build_locked` records with the store path, for example `f"{plan.store.as_posix()}: {exc}"` at `build.py:284`. Or remember the first load failure in `_Embedders` and raise it again without another request.

### IN-02: After `mnv build --collection X`, a new empty collection still has no store, so default `mnv find` fails

**File:** `src/mnv/find.py:140-141`, `src/mnv/build.py:226-228`
**Issue:** By D-17, a build with `--collection eng` adds nothing outside `eng`. So a newly configured empty collection `archive` gets no store. I checked the result: `mnv find deploy` exits 1 with `collection archive has no store at index/archive/layers.duckdb; run mnv build first`. A full `mnv build` then fixes it. The hint is correct, and this matches the accepted contract. But the `resolve_stores` docstring says "`mnv build` writes a store for every configured collection, an empty one included". That is true only for a build without `--collection`.
**Fix:** Change the docstring to "a full `mnv build` writes a store for every configured collection, ...".

### IN-03: `mnv find` loads the store's embedder and embeds the query even for a store with no items

**File:** `src/mnv/find.py:357-362`
**Issue:** Before option A, an empty collection was skipped. It is now searched like any other store. For each empty store, `find` loads its embedder and embeds the query before `load_candidates` returns nothing:
- For model2vec, the model is loaded. On a first run in a project where every collection is empty, that means a download for zero results. (In my experiment, the patched `Model2VecEmbedder.__init__` raised during `mnv find`, not during `mnv build`.)
- For `openai`, the query goes to the provider for an empty collection.

The embedder check before embedding (iteration-2 WR-01) must stay. Only the query embedding could be skipped.
**Fix:** Optional. In the loop at `find.py:361`, call `load_candidates` first, and skip `embed_query` and BM25 when it returns nothing. The model load for model2vec would still happen during the check.

### IN-04: An empty store now also blocks a change of embedder, and the error does not say which store

**File:** `src/mnv/build.py:207-211`, `src/mnv/store.py:219-223`
**Issue:** `_read_store` checks every existing store's identity and stops the whole build on a mismatch (STO-002). An empty collection used to have no store. Now its store must be deleted too before the user can switch embedders, for example from `hash` to `model2vec`. The error is `store uses X, but selected Y. delete the store to rebuild`, which names no path. With several collections, the user cannot tell which stores to delete. The message is older than this change, but option A creates more stores that can trigger it.
**Fix:** Optional. Name `label` in the embedder-mismatch error, as the format error at `store.py:201-203` already does.

### IN-05: The test module docstring still cites the replaced resolution 8

**File:** `tests/test_build_lifecycle.py:5`
**Issue:** The docstring lists "Phase 39 context: D-16, D-17, D-18, resolution 1 and resolution 8." Option A replaces resolution 8, and the test that pinned it is now `test_collection_without_meetings_gets_an_empty_store`, which cites ticket 100.
**Fix:** Replace "and resolution 8" with "resolution 1 and ticket 100 option A (an empty collection gets an empty store)".

---

_Reviewed: 2026-12-14T17:28:59Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
