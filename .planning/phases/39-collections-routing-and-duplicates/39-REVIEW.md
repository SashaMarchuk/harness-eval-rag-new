---
phase: 39-collections-routing-and-duplicates
reviewed: 2026-12-14T12:46:34Z
depth: standard
files_reviewed: 24
files_reviewed_list:
  - README.md
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/duplicates.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/review.py
  - src/mnv/routing.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - tests/conftest.py
  - tests/test_build.py
  - tests/test_build_concurrency.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_route_review.py
  - tests/test_collections_acceptance.py
  - tests/test_collections_config.py
  - tests/test_duplicates.py
  - tests/test_gdrive.py
  - tests/test_manifest.py
  - tests/test_readme_collections.py
  - tests/test_routing.py
  - tests/test_routing_paths.py
findings:
  critical: 0
  warning: 4
  info: 10
  total: 14
  necessity: 0
status: issues_found
---

# Phase 39: Code Review Report

**Reviewed:** 2026-12-14T12:46:34Z
**Depth:** standard
**Files Reviewed:** 24
**Status:** issues_found

## Summary

I reviewed the phase 39 changes since `849429d` against COL-001 to COL-006 in `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`. The phase adds routing, the classify pre-score, review, duplicate links and one store per collection.

I read every source file and its diff in full. I also read `test_build_concurrency.py`, `test_build_lifecycle.py`, `test_collections_acceptance.py`, `test_duplicates.py`, `tests/conftest.py` and `test_readme_collections.py` in detail. The other test files (`test_build`, `test_cli_route_review`, `test_collections_config`, `test_gdrive`, `test_manifest`, `test_routing`, `test_routing_paths`) were scanned for reliability patterns only: sleeps, timeouts, skips and missing assertions.

The main paths match the spec, and the 203 tests in the reviewed test files pass. `uv run ruff check .` is clean. Rule order, the classify margin, the privacy gate on the normal path, the lock, the copy-and-swap and duplicate detection inside one collection all work as specified.

The defects are in failure and lifecycle paths:

- WR-01 (classify failure): a classify provider failure removes meetings that were already stored. I reproduced this: one edit to a collection `description` while classify is down empties every store of its score-routed meetings.
- WR-02 (one failed store write stops the build): removals of excluded or held meetings in that collection and in later collections never run, and the output lines and routing errors are lost.
- WR-03 (exclusion of an unreadable file): a person's `--exclude` is never applied to a meeting whose cache copy is damaged. Its rows stay stored on every later build. I reproduced this.
- WR-04 (stale review pairs): review-band pairs of a collection that was removed from the configuration stay in `mnv review` forever. I reproduced this.

No finding is rated a blocker, and no source data is lost. WR-01, WR-02 and WR-04 recover on a later successful build or with manual cleanup. WR-03 does not recover by itself: it lasts until the user deletes or repairs the cache copy. Its severity reasoning is in the finding.

Two Info items are already logged in `deferred-items.md` (IN-02, IN-03). They stay listed because they are still defects in the reviewed files.

Necessity was assessed with `necessity-review.md`. No finding qualified.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: A classify failure removes meetings that were already stored

**File:** `src/mnv/build.py:217`, `src/mnv/routing.py:93-100`
**Issue:** On a `ProviderError`, `_PreScore.decide` returns `Decision("hold", None, "error", ...)`. The hold itself is by design: `39-RESEARCH.md:223` plans it and `tests/test_routing.py:385-411` pins it. The defect is what the build then does with the stored rows. In `_build_locked`, `removals = set(stored) - members - run.unreadable` treats this error hold like any other hold, so the build deletes a meeting that an earlier build had stored.

The classify cache key is `(sha256, question)`, and the question contains the collection `description`. One edit to a description therefore misses the cache for every file that no rule decides. If classify is down during that build, every score-routed meeting is removed from every store.

Reproduced: build with a working fake classify, then change the `eng` description and make classify exit 3. The next `mnv build` printed `a: removed`, `saved: index/eng/layers.duckdb`, and the store then held 0 meetings.

An unreadable cache copy is handled the other way (T-39-16, `run.unreadable`): it keeps its rows. The cost here is a full re-embed on the next good build, which may mean many requests to a remote embed provider.

Keeping stored rows while the routing row says `hold` bends COL-003 ("held files SHALL NOT be ... stored in a collection"). So a person must choose: keep the rows that an earlier, successful decision placed there, or keep today's strict removal and document the cost.
**Fix:** Keep the hold row (so `mnv review` still lists the file and `test_classify_failure_holds_with_a_safe_reason` stays valid), and only skip the removal:

```python
# routing.py: RoutingRun gets `undecided: set[str]`
decision = pre_score.decide(file, run)
if decision.basis == "error":
    run.undecided.add(meeting_id)   # still saved as a hold row
run.decisions[meeting_id] = decision

# build.py, _build_locked
removals = set(stored) - members - run.unreadable - run.undecided
```

Only meetings that are already stored are kept. A new file whose classify fails is still held and never stored. Add a test: stored by score, description changed, classify fails, the meeting is still in the store and the build exits 1.

### WR-02: One failing store write stops every later collection, including privacy removals

**File:** `src/mnv/build.py:265-293`, `src/mnv/build.py:409-418`
**Issue:** `save_decisions` commits the new routing first (line 265). The build then writes the plans in name order. When `_write_collection` raises a `StoreError`, the exception leaves `_build_locked` at once. Common causes are an embed provider error while a new meeting is inserted, and a file that cannot build layers. The consequences:

1. The failing collection's temp copy is dropped, and its removals go with it. A meeting the person just excluded, or a meeting that is now held, stays in that store.
2. Every later collection is skipped. Their removals (moved, held, excluded meetings) never run, so the manifest says "excluded" while the store still serves the meeting.
3. `result.lines` for stores that were already swapped, and every `run.errors` entry (classify failures, unreadable files), are never printed. The user sees one error line.

COL-003 requires that held and excluded files are not stored. Here, removing them depends on unrelated embedding work succeeding.
**Fix:** Catch the `StoreError` for each plan, record it in `result.errors`, and go on to the next plan. Extend `result.errors` with `run.errors` even on failure. When the failed plan had removals, write that collection once more as a removal-only plan, built the same way as the `--collection` branch (`build.py:219-242`):

- Recompute `links` over `set(stored) & members`, not over all `members`. The failed plan's links may point at a meeting whose insert just failed and so is not in the store.
- Recompute `relinks` from those links.
- Set `inserts=set()`, `changed=set()`, `removal_only=True` and `order=sorted(removals | relinks)`.
- Wrap the retry in its own `try`, so a second failure is recorded and does not abort the loop.

Add a test: two collections, a person excludes a meeting in `finance`, and the embed provider fails while a new meeting is inserted into `eng`. Assert that the excluded meeting leaves `finance` and the build exits 1.

### WR-03: A person's `--exclude` is never applied to a meeting whose cache copy cannot be read

**File:** `src/mnv/routing.py:225-235`, `src/mnv/build.py:217`
**Issue:** `route_manifest` reads and parses the cache copy before it looks at the person decision. On `OSError` or `ValueError`, the meeting goes into `run.unreadable` with no decision, and `_build_locked` never removes an unreadable meeting.

Reproduced:

1. Sync and build one meeting into `eng`.
2. Write `b"\xc3\x28"` over its cache copy, as `test_unreadable_cache_keeps_rows_and_exits_1` does.
3. Run `mnv review KEY --exclude`. It printed `2026-01-05-eng-standup	excluded	person`.
4. Run `mnv sync` and `mnv build` twice.

Sync printed `unchanged` and did not repair the cache, because `record_entry` rewrites a copy only when it is missing (`src/mnv/sources.py:205`). Each build exited 1 with `cannot read 2026-01-05-eng-standup: cannot decode the file as UTF-8 or UTF-16`. Afterwards `index/eng/layers.duckdb` still held the meeting.

COL-003 says the decision "SHALL win over rules and scores on every later build", and that excluded files are not stored. Here the routing row says `excluded` while the rows stay searchable, and no number of builds changes that.

Why Warning and not Critical: it needs a cache copy damaged outside mnv, and every build exits 1 and names the meeting. The user is told something is wrong, although not that an excluded meeting is still stored. If the project treats a person's exclusion as a hard privacy promise, raise this to Critical.
**Fix:** A person decision needs no file content. Apply an exclusion even when the file cannot be read:

```python
person = people.get(meeting_id)
try:
    file = _read_file(row, config)
except (OSError, ValueError) as exc:
    run.errors.append(...)
    if person is not None and person["collection"] is None:
        run.excluded_unreadable.add(meeting_id)  # remove from every store
    else:
        run.unreadable.add(meeting_id)            # T-39-16: keep rows
    continue
```

In `_build_locked`, add `run.excluded_unreadable` to every store's removals, also outside `--collection`. A person decision to another collection still needs the content to insert, so keep T-39-16 behaviour for it, but remove the meeting from any store other than the decided one.

### WR-04: Review-band pairs of a removed collection stay in `mnv review` forever

**File:** `src/mnv/build.py:288`, `src/mnv/review.py:59-62`
**Issue:** `_save_pairs` replaces `duplicate_pairs` rows only for collections that have a plan. Plans exist only for configured collections. `review_lines` lists every row in `duplicate_pairs` with no check against `config.collections`.

Reproduced: two collections, each with one review-band pair. After `fin` was removed from `mnv.yaml`, `mnv build` warned `index/fin is not a configured collection; ignored`. `mnv review` still printed `2026-11-04-b	fin	possible duplicate of 2026-11-04-b-eaa15ce2	similarity 0.40`, next to the same two meetings listed as held. Nothing short of manual SQL clears that row.

In the same reproduction, the two now-held meetings also stay in `index/fin/layers.duckdb`. The spec explicitly allows that ("ignored with a warning"), but the README sentence "Held and excluded files are never embedded or stored" is then not true. Document it.
**Fix:** In a full build (`collection is None`), delete pairs of collections that are no longer configured:

```python
manifest.execute(
    f"DELETE FROM duplicate_pairs WHERE collection NOT IN ({','.join('?' * len(names))})",
    names,
)
```

Or have `review_lines` take `config` and filter by `config.collections`. Add a README note that the store folder of a removed collection keeps its meetings until the user deletes it.

## Info

### IN-01: `mnv route --dry-run` and `mnv review` migrate a version 1 manifest

**File:** `src/mnv/manifest.py:87-90`, `src/mnv/cli.py:375-377`, `src/mnv/cli.py:389-393`
**Issue:** `open_manifest` always runs `executescript(SCHEMA)`, which creates the four routing tables. On `user_version < 2` it also runs `_migrate`, which adds `files.source_path` and bumps `user_version`. COL-001 and COL-003 say the dry run "writes nothing", and the README says it "changes nothing". On the first run after an upgrade, both are false. The migration itself is benign.
**Fix:** Open the manifest read-only for the dry run and the review listing (`sqlite3.connect(f"file:{path}?mode=ro", uri=True)`). Route a version 1 manifest with `source_path` treated as NULL, or tell the user to run `mnv sync` first.

### IN-02: `mnv review` lists held files that a later sync removed (logged in deferred-items.md)

**File:** `src/mnv/review.py:40-44`
**Issue:** The join has no `files.status != 'removed'` filter. A removed file stays in the held list until the next `mnv route` or `mnv build`. `record_decision` then refuses it with "meeting ... is removed", so the list offers an action that fails.
**Fix:** Add `AND files.status != 'removed'` to the `WHERE` clause.

### IN-03: A Google Doc titled `*.txt` is parsed with its title as the file name (logged in deferred-items.md)

**File:** `src/mnv/routing.py:157`
**Issue:** `doc_export = name_suffix(name) != PurePosixPath(row["cache_path"]).suffix` cannot detect a Doc whose title ends in `.txt`. The build then takes the date from the title, not the Drive created time, so the date differs from what sync used. This date feeds the COL-004 Jaccard date guard.
**Fix:** Store the mime type, or a `doc_export` flag, in the manifest at sync time.

### IN-04: Invisible U+2028/U+2029 literals in source, and a copy of `format_line`

**File:** `src/mnv/review.py:28`
**Issue:** The two `.replace(...)` calls on this line hold the raw characters U+2028 (LINE SEPARATOR) and U+2029 (PARAGRAPH SEPARATOR) as their first arguments. Both are correct, but they are invisible in editors and in `git diff`. `str.splitlines()` also treats them as line breaks. `src/mnv/sources.py:63` uses the escapes `"\u2028"` and `"\u2029"` for the same logic.
**Fix:** Use the escapes, or factor one `_field` helper that `format_line` and `review_lines` share.

### IN-05: The lazy imports in `cli.py` have no effect; every command imports `fcntl`

**File:** `src/mnv/cli.py:32`, `src/mnv/cli.py:353`, `src/mnv/cli.py:367`, `src/mnv/build.py:19`
**Issue:** `from mnv.build import BuildError` at module top already imports `mnv.build`, and with it duckdb, embeddings, routing and `fcntl`. `mnv.review` also imports `mnv.routing` at the top. The function-level imports in `_run_build` and `_run_route` therefore add nothing. `fcntl` is POSIX-only, so every `mnv` command now fails to import on Windows. CI runs only on `ubuntu-latest` and the repo claims no Windows support, so this is Info.
**Fix:** Move `BuildError` and `ReviewError` into a light module, or import them lazily too. Alternatively, drop the function-level imports.

### IN-06: The classify score cache ignores the classify model and the reader format, and is never pruned

**File:** `src/mnv/routing.py:90-102`, `src/mnv/routing.py:128-133`, `src/mnv/routing.py:268-271`
**Issue:** `classify_scores` is keyed by `(sha256 of the raw bytes, question)`. If the user switches `models.classify` to another model, the old model's scores keep deciding. If the user changes a source's `format`, the text sent to classify changes but the key does not. Rows for old content hashes are never deleted, and the whole table is loaded into memory on every route.
**Fix:** Add the classify provider identity to the key, for example `provider + model` (and `format`). Delete rows whose `sha256` no current file has in `save_decisions`.

### IN-07: Rule conditions that match silently wrong or never match

**File:** `src/mnv/config.py:687-717` (`_build_rule`), `src/mnv/routing.py:184-186`
**Issue:** `folder: "eng"` (no trailing `/`) also matches `engineering/x.txt`, and `folder: "./eng/"` or `"/eng/"` never matches. A `source:` value is not checked against `sources` or `upload`, so a typo makes a rule that never matches, with no warning. The README documents the trailing `/`, so this is a usability trap, not a spec violation.
**Fix:** Warn, or refuse, when `folder` lacks a trailing `/` or starts with `/` or `./`. Refuse a `source` that is neither configured nor `upload`.

### IN-08: The summarize half of the COL-003 acceptance test cannot fail today

**File:** `tests/test_collections_acceptance.py:95-171`
**Issue:** No code in `src/mnv` calls the `summarize` role (a grep for `summarize` outside `config.py` finds nothing). So `assert marker not in summarized()` always passes. The docstring claims a positive control, but only the embed fake has one. The test still guards a future regression, but today it proves nothing about summarize.
**Fix:** State in the docstring that summarize has no caller in this phase. Add a positive control once a code path calls summarize.

### IN-09: `mnv review KEY` races a running build

**File:** `src/mnv/review.py:95-120`, `src/mnv/build.py:206`, `src/mnv/build.py:265`
**Issue:** `record_decision` does not take `.build.lock`. A running build calls `route_manifest` before the person decision exists and `save_decisions` after it. `INSERT OR REPLACE` then overwrites the person's routing row with the old `hold`, so the file shows as held again until the next build. `person_decisions` itself survives, so this heals itself.
**Fix:** Take the build lock in `record_decision`, failing with "a build is running". Or make `save_decisions` skip routing rows whose `routed_at` is newer than the run's start.

### IN-10: An unreadable primary leaves two primaries in one duplicate group

**File:** `src/mnv/build.py:216-217`, `src/mnv/build.py:249`
**Issue:** When the primary U of a group becomes unreadable, it is kept in the store (T-39-16) but left out of `members`. `_links` then gives its duplicate V `duplicate_of = None`, and `_relinks` writes that. Both U and V are now primaries, so once phase 40 hides non-primaries, both show in search.
**Fix:** Compute links over `members | (set(stored) & run.unreadable)`, using the stored transcript facts. Or keep the stored `duplicate_of` of every meeting whose group contains an unreadable member.

---

_Reviewed: 2026-12-14T12:46:34Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
