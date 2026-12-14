---
phase: 39-collections-routing-and-duplicates
reviewed: 2026-12-14T13:57:09Z
depth: standard
iteration: 4
files_reviewed: 3
files_reviewed_list:
  - src/mnv/cli.py
  - src/mnv/manifest.py
  - tests/test_cli_route_review.py
findings:
  critical: 0
  warning: 0
  info: 14
  total: 14
  necessity: 0
status: clean
---

# Phase 39: Code Review Report (iteration 4)

**Reviewed:** 2026-12-14T13:57:09Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** clean

## Summary

This is the fourth review of phase 39 (collections, routing and duplicates). It is incremental: it checks only commit `b1a45d6`, which came after the iteration-3 review commit `3ddd8ac`. `b1a45d6` makes `mnv route --dry-run` and the `mnv review` listing read a private copy of the manifest, so that they never migrate it. I checked it against COL-001 ("prints the same decisions and writes nothing") and COL-003 ("without changing anything") in `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`.

`git diff --name-only 3ddd8ac..HEAD` shows `src/mnv/cli.py`, `src/mnv/manifest.py`, `tests/test_cli_route_review.py` and `39-VERIFICATION.md`. For context I also read `route_manifest` and `save_decisions` in `src/mnv/routing.py` and `review_lines` in `src/mnv/review.py`. Those files did not change.

Gates on this tree: `uv run pytest` passed with 2005 tests (5 deselected). `uv run ruff check .` is clean.

The fix closes IN-01: the manifest file keeps its bytes and its `user_version`. No Critical or Warning finding is open, so the status is `clean`. The new items are Info.

The main new item is IN-13. The old code left the `.mnv` folder unchanged in the common case: a version 2 manifest that no process has open. The new code leaves a 32 KB `manifest.sqlite-shm` and an empty `manifest.sqlite-wal` there after every dry run and every review listing. I count it as Info, not Warning, for two reasons:

- Plan 39-04 (`39-04-PLAN.md:119`) defines the "writes nothing" check with folder listings that ignore these two names.
- The manifest data does not change.

If a person reads "writes nothing" strictly, so that SQLite's helper files count too, IN-13 is a Warning. Its one-line fix is tested (see IN-13).

| Finding | Status |
|---|---|
| WR-01 | Declined (spec-bound), not counted |
| WR-02 to WR-05 | Fixed in iterations 2 and 3 |
| IN-01 (dry run and review listing migrate a version 1 manifest) | Fixed in `b1a45d6`. The side effect that is left is IN-13 |
| IN-02 to IN-12 | Carried over unchanged. Their files and lines did not change |
| IN-13 to IN-15 | New Info |

I assessed necessity with `necessity-review.md`. The new code has no guard for a state that cannot occur. The on-disk copy is needed because `open_manifest` requires WAL mode, which `:memory:` does not support (IN-15 suggests another way). The `timeout=30` on the source connection covers a real wait: the source can be in a non-WAL journal mode or hold a lock. So there are no necessity findings.

## Verified fixes

**IN-01 (`src/mnv/manifest.py:100-118`, `src/mnv/cli.py:375-382`, `src/mnv/cli.py:397-400`), fixed in `b1a45d6`.** `manifest_snapshot` opens the real file with `?mode=ro`. It copies the file with the SQLite backup API into a `TemporaryDirectory`. Then it runs `open_manifest` (schema and migration) on the copy only. I checked each point the task names, with scratch scripts outside the repository:

- **The new test is a real regression test.** I put the `3ddd8ac` versions of `cli.py` and `manifest.py` under the current tests. `test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged` then fails on the byte comparison at line 403.
- **Committed WAL data is copied.** A writer kept its connection open with frames in the WAL that were not checkpointed. The snapshot saw the committed row.
- **A transaction in progress is skipped.** A writer held `BEGIN IMMEDIATE` with an uncommitted insert. The snapshot did not see that row and did not wait. WAL readers do not block on a writer.
- **A crashed writer.** A child process committed and then called `os._exit` (non-empty WAL, no checkpoint). The `mode=ro` snapshot saw the row and left the main file byte-identical.
- **Exceptions.** An exception raised inside `with manifest_snapshot(...)` closes the copy connection, and the `mnv-manifest-*` temp folder is removed. On error, `contextmanager` throws into the generator at `yield`, so `closing` and `TemporaryDirectory` both unwind.
- **Unusual paths.** A data folder named `a b#c?d%20e` works. `Path.as_uri()` percent-encodes `#`, `?` and `%`, so `?mode=ro` stays the only query.
- **Same output.** `route_manifest` reads transcripts through `config.data_dir / cache_path`, not through the connection's file, and the classify cache is written only by `save_decisions`. So the dry run on the copy routes the same files with the same cached scores. The test asserts `route == dry` (line 413).
- **The review listing sees the same rows.** `review_lines` only reads. The version 2 listing tests pass through the snapshot: `tests/test_cli_route_review.py:220`, `:238` and `tests/test_build_lifecycle.py:350`.
- **No other read path migrates.** `open_manifest` is now called only by commands that write: `mnv sync` (`sources.py:525`), `mnv add` (`upload.py:77`), `mnv build` (`build.py:213`, `build.py:277`), `mnv route` without `--dry-run` (`cli.py:380`) and `mnv review KEY` (`cli.py:408`). No other module calls `sqlite3.connect` on the manifest.

## Declined (spec-bound)

**WR-01: a classify failure removes meetings that were already stored** (`src/mnv/routing.py:97-103`, `src/mnv/build.py:224`). Unchanged since iteration 3. COL-002 and COL-003 require this behaviour, so it is not counted.

## Narrative Findings (AI reviewer)

No Critical or Warning finding is open. The Info items follow.

## Info

### IN-02: `mnv review` lists held files that a later sync removed (logged in deferred-items.md)

**File:** `src/mnv/review.py:40-44`
**Issue:** The join does not filter `files.status != 'removed'`. The listed file then fails in `record_decision` with "meeting ... is removed". The next build deletes the routing row, so the gap lasts from the sync to the next build.
**Fix:** Add `AND files.status != 'removed'` to the `WHERE` clause.

### IN-03: A Google Doc titled `*.txt` is parsed with its title as the file name (logged in deferred-items.md)

**File:** `src/mnv/routing.py:160`
**Issue:** `doc_export` cannot detect a Doc whose title ends in `.txt`. The build then takes the date from the title instead of the Drive created time. That date feeds the COL-004 date guard.
**Fix:** Store the mime type, or a `doc_export` flag, in the manifest at sync time.

### IN-04: Invisible U+2028/U+2029 literals in source, and a copy of `format_line`

**File:** `src/mnv/review.py:28`
**Issue:** The two `.replace(...)` calls hold the raw LINE SEPARATOR and PARAGRAPH SEPARATOR characters. Editors and `git diff` do not show them. `src/mnv/sources.py:63` uses the `"\u2028"` and `"\u2029"` escapes for the same logic.
**Fix:** Use the escapes, or share one helper with `format_line`.

### IN-05: The lazy imports in `cli.py` have no effect, and every command imports `fcntl`

**File:** `src/mnv/cli.py:32`, `src/mnv/cli.py:46`, `src/mnv/cli.py:353`, `src/mnv/cli.py:367`, `src/mnv/build.py:19`
**Issue:** The top-level `from mnv.build import BuildError` already imports duckdb, routing and the POSIX-only `fcntl`. So the imports inside the functions add nothing, and no `mnv` command can import on Windows. CI runs only on Linux.
**Fix:** Move `BuildError` and `ReviewError` into a light module, or drop the imports inside the functions.

### IN-06: The classify score cache ignores the classify model and the reader format, and is never pruned

**File:** `src/mnv/routing.py:90-106`, `src/mnv/routing.py:131-136`, `src/mnv/routing.py:300-303`
**Issue:** The cache key is `(sha256 of the raw bytes, question)`. After a change of `models.classify` or of a source `format`, the old scores still decide. Rows for old hashes are never deleted.
**Fix:** Add the provider and model (and the format) to the key. Delete rows whose `sha256` no current file has.

### IN-07: Rule conditions that match the wrong files or never match, with no warning

**File:** `src/mnv/config.py:687` (`_build_rule`), `src/mnv/routing.py:189`
**Issue:** `folder: "eng"` also matches `engineering/x.txt`. `folder: "./eng/"` and `"/eng/"` never match. A misspelled `source:` value makes a rule that never matches, with no warning.
**Fix:** Warn or refuse when `folder` lacks a trailing `/` or starts with `/` or `./`. Refuse a `source` that is neither configured nor `upload`.

### IN-08: The summarize half of the COL-003 acceptance test cannot fail today

**File:** `tests/test_collections_acceptance.py:95-171`
**Issue:** No code in `src/mnv` calls the `summarize` role. So `assert marker not in summarized()` always passes.
**Fix:** Say this in the docstring. Add a positive control once a code path calls summarize.

### IN-09: `mnv review KEY` races a running build

**File:** `src/mnv/review.py:95-120`, `src/mnv/build.py:213-214`, `src/mnv/build.py:266`, `src/mnv/routing.py:283-299`
**Issue:** `record_decision` does not take `.build.lock`. A build that routed before the decision then overwrites the person's routing row in `save_decisions`. Since `dd0ad5a`, this also covers unreadable files with a person decision: before, `save_decisions` left their rows alone. The `person_decisions` row is never overwritten, so the next build repairs the routing row.
**Fix:** Take the build lock in `record_decision`. Or skip routing rows newer than the run's start.

### IN-10: An unreadable primary leaves two primaries in one duplicate group

**File:** `src/mnv/build.py:217-224`, `src/mnv/build.py:249`, `src/mnv/build.py:354`
**Issue:** An unreadable primary keeps its rows (T-39-16) but is not in `members`. Link detection then makes its duplicate a primary too. Once phase 40 hides non-primaries, search shows both meetings. `_removal_plan` (line 354), also used by the WR-02 retry, computes links the same way.
**Fix:** Compute links over `members | (set(stored) & kept unreadable)` using the stored transcript facts. Or keep the stored `duplicate_of` in any group that has an unreadable member.

### IN-11: The WR-02 retry relinks meetings by their new content while the store keeps the old content

**File:** `src/mnv/build.py:290-299`, `src/mnv/build.py:354-355`
**Issue:** The retry computes links over `set(plan.stored_links) & plan.members`. This set includes a stored meeting whose content changed (a `changed` insert). `_links` reads its new transcript from `run.files`, but the failed write left the old text in the store. So the retry can write a `duplicate_of` that the stored text does not support, until the next successful build re-inserts the meeting. The `--collection` removal-only branch already did this before the fix (line 238), so this is not new behaviour.
**Fix:** In the retry, leave changed meetings out of the link computation and keep their stored `duplicate_of`. For example, pass `kept = {m for m in stored & members if stored sha256 == run.files[m].sha256}`. This needs the stored digests, which `_Store.meetings` already holds.

### IN-12: `held: N` leaves out an unreadable file whose kept routing row is a hold

**File:** `src/mnv/build.py:309`, `src/mnv/routing.py:304-308`, `src/mnv/review.py:40-44`
**Issue:** An unreadable file with no person decision keeps its previous routing row (T-39-16). When that row is a `hold` (for example `no rule matched`), `mnv review` lists the file. But `held: N` counts only `all_decisions(run)`, which has no entry for this file. So the build's count is lower than the `mnv review` list. This existed before `dd0ad5a`; the fix closed the same gap only for files with a person decision. The build still names the file in a `cannot read` error and exits 1. Reproduced: with only the `eng/` rule, `2026-02-01-f1` is held and the first build prints `held: 1`. After its cache is damaged, the next build prints no `held:` line, while `mnv review` still lists `2026-02-01-f1` with `no rule matched`.
**Fix:** Count the kept `hold` rows of `run.unreadable - set(run.unreadable_decisions)` in `held: N`. Or document that the count covers only files routed in this build.

### IN-13: The snapshot leaves `manifest.sqlite-shm` and `manifest.sqlite-wal` in the data folder, and the test cannot see them

**File:** `src/mnv/manifest.py:109-116`, `tests/test_cli_route_review.py:95-101`, `tests/test_cli_route_review.py:402-405`
**Issue:** The source connection opens the real manifest with `mode=ro`. A read-only connection to a WAL database creates the `-shm` and `-wal` files when they are missing. It cannot delete them when it closes, because only a read-write connection removes them. I reproduced this with the CLI on a version 2 manifest after `mnv sync` and `mnv route`:

- Before `b1a45d6`: `mnv route --dry-run` and `mnv review` left only `manifest.sqlite`. The read-write `open_manifest` connection removed both files when it closed.
- At `b1a45d6`: both commands leave `manifest.sqlite-shm` (32768 bytes) and `manifest.sqlite-wal` (0 bytes). The files stay until the next write command closes the manifest.

The data is not at risk: the main file keeps its bytes, and SQLite rebuilds the `-shm` index. Plan 39-04 ignores these two names in its "writes nothing" check (`39-04-PLAN.md:119`), so this item is Info. But the commit's goal, "a reader never writes the real one", is not met at folder level. The test cannot catch it, for three reasons:

- `_listing` drops both names.
- The test checks only the size of the `-wal` file.
- The comment on line 402 says the `-shm` file is empty. It is 32 KB of WAL index.

The iteration-3 text of IN-01 suggested `file:...?mode=ro`, and the commit followed it. This item replaces that advice with `mode=rw`.
**Fix:** Open the source with `mode=rw` instead of `mode=ro`. `mode=rw` never creates the file, and the backup issues no write. As the last connection, it removes `-wal` and `-shm` when it closes. I tested this one-line change on a scratch copy of the tree:

- `tests/test_cli_route_review.py`, `tests/test_manifest.py` and `tests/test_build_lifecycle.py` pass (50 tests).
- After the dry run and the review listing, the folder holds only `manifest.sqlite`.
- A clean version 1 manifest stays at `user_version` 1, byte-identical.
- With another writer open, nothing is deleted.
- A WAL left non-empty by a crashed writer is checkpointed into the main file. The content is the same but the bytes change, as with the old `open_manifest`.

```python
source_uri = f"{(data_dir / MANIFEST_FILE).resolve().as_uri()}?mode=rw"
```

In the new test, compare the full folder listing without ignoring `-wal` and `-shm`. For example, compare `sorted(p.name for p in manifest.parent.iterdir())` before and after. Then remove the comment on line 402 and the `-wal` size check. Also update the `manifest_snapshot` docstring: the real file is opened only to read, but not with a read-only flag.

### IN-14: A read-only data folder fails the dry run and the listing with "attempt to write a readonly database"

**File:** `src/mnv/manifest.py:109-116`, `src/mnv/cli.py:377`, `src/mnv/cli.py:399`
**Issue:** When `.mnv/` is read-only and no `-shm` file exists, SQLite cannot create the WAL index. `manifest_snapshot` then raises `sqlite3.OperationalError: attempt to write a readonly database`. The CLI prints this for two commands that now promise only to read. This is not a regression: before `b1a45d6`, `open_manifest` failed with the same error (reproduced). The `mode=rw` fix from IN-13 fails the same way (tested). But the message points the user at a write that the command does not make.
**Fix:** Catch `sqlite3.OperationalError` around the source open and raise `ManifestError("cannot read the manifest: <folder> is not writable, and SQLite needs it for the WAL index")`. Or document this limit.

### IN-15: Each dry run and review listing writes a full copy of the manifest to the system temp folder

**File:** `src/mnv/manifest.py:110-118`
**Issue:** The copy holds meeting names, source paths, person decisions and classify scores. `TemporaryDirectory` creates the folder with mode 0700, and a normal exit or an exception removes it (verified). But a `SIGKILL` or a power loss leaves the copy in the system temp folder, outside `.mnv/`. A large manifest can also fill a small tmpfs (`database or disk is full`).
**Fix:** Back up into `sqlite3.connect(":memory:")`, then run the schema and `_migrate` on that connection. To do this, split the schema-and-migrate part out of `open_manifest` (for example `_prepare(conn)`), and skip the WAL check for the copy. Nothing then reaches the disk.

---

_Reviewed: 2026-12-14T13:57:09Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
