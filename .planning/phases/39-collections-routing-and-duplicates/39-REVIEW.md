---
phase: 39-collections-routing-and-duplicates
reviewed: 2026-12-14T13:20:44Z
depth: standard
iteration: 3
files_reviewed: 5
files_reviewed_list:
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/routing.py
  - src/mnv/review.py
  - tests/test_build_lifecycle.py
findings:
  critical: 0
  warning: 0
  info: 12
  total: 12
  necessity: 0
status: clean
---

# Phase 39: Code Review Report (iteration 3)

**Reviewed:** 2026-12-14T13:20:44Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** clean

## Summary

This is the third and final review of phase 39 (collections, routing and duplicates). It checks commit `dd0ad5a`, the fix for WR-05, against COL-001 and COL-003 in `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`.

`dd0ad5a` changes `src/mnv/build.py`, `src/mnv/cli.py`, `src/mnv/routing.py` and `tests/test_build_lifecycle.py`. I also read `src/mnv/review.py`, because `mnv review` reads the routing rows that the fix now writes. `git diff --name-only 25c5f94..HEAD` shows that no other file changed since the iteration-2 review. The Info items in those other files (`src/mnv/manifest.py`, `src/mnv/config.py`, `tests/test_collections_acceptance.py`) are carried over unchanged. Their line numbers did not move.

Gates on this tree: `uv run pytest` passed with 2004 tests (5 deselected). `uv run ruff check .` is clean.

WR-05 is fixed. No Critical or Warning finding is open, so the status is `clean`.

The status of all findings:

| Finding | Status |
|---|---|
| WR-01 (classify failure removes stored meetings) | Declined (spec-bound), not counted |
| WR-02 (one failed store write stops the build) | Fixed in iteration 2 |
| WR-03 (`--exclude` of an unreadable file) | Fixed in iteration 2; its hold-case gap was WR-05 |
| WR-04 (stale review pairs of a removed collection) | Fixed in iteration 2 |
| WR-05 (a hold of an unreadable file is not stored) | Fixed in `dd0ad5a`, see "Verified fixes" |
| IN-01 to IN-11 | Still present, carried over as Info; line numbers updated |
| IN-12 | New Info, a held-count gap that existed before the fix |

I assessed necessity with `necessity-review.md`. The new code guards only states that can occur. For example, `previous` in `save_decisions` can be `None`: a routing row is dropped when its file leaves the manifest, and a person decision is never dropped. So there are no necessity findings.

## Verified fixes

**WR-05 (`src/mnv/routing.py:281-299`, `src/mnv/routing.py:316-318`, `src/mnv/build.py:309`, `src/mnv/cli.py:379-380`).** `save_decisions` now writes the person decision of each unreadable file as its routing row. It does so inside the same `BEGIN IMMEDIATE` transaction as the other rows. The stored `date` is kept, because the file cannot be parsed for a new one. `rule` and `scores` are `NULL`, as `record_decision` writes them (`src/mnv/review.py:107-119`). The new rows are not added to `run.decisions`, so the `run.files[meeting_id]` lookup at `routing.py:265` cannot raise `KeyError`. `all_decisions` merges two dicts whose keys never overlap: `route_manifest` puts an unreadable file only in `unreadable_decisions` (`routing.py:239-248`). Both the `held: N` count and the `mnv route` output use `all_decisions`.

I checked each case the task names. I ran scratch tests built on the helpers in `tests/test_build_lifecycle.py`. All passed.

- **Hold.** The routing row becomes `('hold', None)` with the reason `person decision names unknown collection finance`. `mnv review` lists the file with its stored date `2026-01-05`, not `no date`. `held: 2` counts it next to `2026-02-01-f1`.
- **Exclusion and move.** I set the routing row of an unreadable file to a stale `hold` with direct SQL, to simulate the IN-09 race (the `person_decisions` row stayed intact). The build repaired the row to `('exclude', None)` and to `('collection', 'finance')`. The date stayed `2026-01-05` in both cases. Before the fix, such a stale row was kept until the file became readable again.
- **`mnv route --dry-run`.** It prints `2026-01-05-eng-standup\theld\tperson decision names unknown collection finance` and the `cannot read` error, and exits 1. The routing rows, including `routed_at`, are the same before and after. `mnv review` still prints `nothing to review`. A plain `mnv route` then writes the hold row. This matches COL-001 ("prints the same decisions and writes nothing") and COL-003.
- **`--collection`.** `mnv build --collection ops` with `finance` removed from the configuration removed the meeting from `eng` and wrote the hold row. It printed `held: 2`. Routing rows are written for every file in every build, whatever `--collection` names, as before.
- **Repeat and reversal.** A second build exits 1, prints `held: 2` and no second `removed` line. After `finance` is configured again, the row flips back to `('collection', 'finance')` and the file leaves the `mnv review` list.
- **Removed file.** When the source file is deleted and `mnv sync` runs, `route_manifest` skips the file (`status != 'removed'`, `routing.py:230`). It is in neither `run.unreadable` nor `unreadable_decisions`, so `save_decisions` deletes its routing row. The next build prints `held: 1` and exits 0. Between the sync and the build, `mnv review` still lists the removed file. That is the existing IN-02, not a regression.

The committed test (`tests/test_build_lifecycle.py:346-356`) now asserts the hold row, the `held: 2` line, the `mnv review` line and the dry-run line. It does not assert that the dry run writes nothing, nor the date. The scratch tests above covered both.

One side effect: a moved unreadable file now prints as `2026-01-05-eng-standup\tfinance\tperson` in the dry run (reproduced, exit 1), while it is in no store. This is not a defect. The routing row records the person's decision, and the build exits 1 and names the meeting in a `cannot read` error. No spec sentence says the routing row must match the store contents.

**WR-02 (`src/mnv/build.py:274-308`), fixed in iteration 2.** The loop catches `StoreError` for each plan and goes on to the next plan. `run.errors` goes into `result.errors` before any write (line 274), so a store failure no longer hides routing errors. A failed full plan that had removals is written once more as a removal-only plan (lines 290-306). Its links cover `stored & members`, so a failed insert is never a link target. The retry has its own `try`, and a second failure is recorded (line 303). `_save_pairs` runs only for a plan that was written. Removal-only plans never load the embedder. IN-11 is a small leftover.

**WR-03 (`src/mnv/routing.py:238-248`, `src/mnv/build.py:224`, `src/mnv/build.py:372-384`), fixed in iteration 2.** `route_manifest` saves the person decision of an unreadable file in `run.unreadable_decisions`. `_unreadable_kept` handles each case as the spec needs:

- With no person decision, the file keeps its rows (T-39-16, the earlier threat-model decision to keep the rows of an unreadable file).
- With an exclusion or a hold, the file leaves every store.
- With a decision for collection X, the file leaves every store except X.

`removals` is computed before the `--collection` branch, so the removals also run outside `--collection`. Since `dd0ad5a`, the routing row of the file is also written by `save_decisions` (see WR-05).

**WR-04 (`src/mnv/build.py:267-272`), fixed in iteration 2.** Every build deletes the `duplicate_pairs` rows of collections that are no longer configured. The manifest connection is autocommit (`src/mnv/manifest.py:82`, `isolation_level=None`), so the `DELETE` is committed without an explicit transaction. `names` is never empty because `build` refuses an empty collection list (line 148). The SQL uses only `?` placeholders.

## Declined (spec-bound)

**WR-01: a classify failure removes meetings that were already stored** (`src/mnv/routing.py:97-103`, `src/mnv/build.py:224`). The behaviour is still present: a classify `ProviderError` holds the file, and the build removes its stored rows. It does not violate the spec. COL-002 says a file without a confident score is held. COL-003 says held files "SHALL NOT be ... stored in a collection". The fix proposed in the first review would keep stored rows for a held file, which contradicts COL-003. The cost is a full re-embed after classify recovers. Changing this needs an OpenSpec change first. It is not counted as an open finding.

## Narrative Findings (AI reviewer)

No Critical or Warning finding is open. The Info items follow.

## Info

### IN-01: `mnv route --dry-run` and `mnv review` migrate a version 1 manifest

**File:** `src/mnv/manifest.py:87-90`, `src/mnv/cli.py:375-378`, `src/mnv/cli.py:390-395`
**Issue:** `open_manifest` always runs `executescript(SCHEMA)`. When `user_version < 2`, it also runs `_migrate`. COL-001 and COL-003 say the dry run "writes nothing", but the first run after an upgrade changes the manifest. The migration itself does no harm. Not changed since iteration 1.
**Fix:** Open the manifest read-only for the dry run and the review listing (`file:...?mode=ro`). Or tell the user to run `mnv sync` first.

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

---

_Reviewed: 2026-12-14T13:20:44Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
