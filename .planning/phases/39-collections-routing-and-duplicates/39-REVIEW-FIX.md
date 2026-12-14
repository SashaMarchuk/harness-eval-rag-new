---
phase: 39-collections-routing-and-duplicates
fixed_at: 2026-12-14T13:02:45Z
review_path: .planning/phases/39-collections-routing-and-duplicates/39-REVIEW.md
iteration: 3
findings_in_scope: 5
fixed: 4
skipped: 1
status: all_fixed
---

# Phase 39: Code Review Fix Report

**Fixed at:** 2026-12-14T13:02:45Z
**Source review:** .planning/phases/39-collections-routing-and-duplicates/39-REVIEW.md
**Iteration:** 3 (the --auto loop: iteration 1 fixed WR-02 to WR-04; iteration 2 re-review found WR-05; iteration 3 re-review is clean)

**Summary:**
- Findings in scope: 5 (fix scope `critical_warning`: WR-01 to WR-05; the Info findings are out of scope)
- Fixed: 4 (WR-02, WR-03, WR-04, WR-05)
- Skipped: 1 (WR-01, declined because the proposed fix conflicts with COL-003)

All three fixes change state handling in the build. Each one has regression tests that failed before the fix. Their status is `fixed: requires human verification`, so a person should confirm the logic before the phase moves on.

## Fixed Issues

### WR-02: One failing store write stops every later collection, including privacy removals

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/build.py`, `tests/test_build_lifecycle.py`
**Commit:** 4d7761f
**Applied fix:**
- The write loop in `_build_locked` now catches `StoreError` for each plan. It records the error in `result.errors` and goes on to the next collection.
- When the failed plan had removals, the store is written once more as a removal-only plan. This plan comes from the new helper `_removal_plan`, which the `--collection` branch also uses now. Its links are computed over the stored meetings that are still members (`set(stored) & members`), so a failed insert is never a link target. The retry has its own `try`. A second failure adds the line `cannot remove meetings from <store>: <error>`.
- `run.errors` (routing errors such as unreadable files and classify failures) now go into `result.errors` before any store is written, so a store failure no longer hides them.
- Review-band pairs are saved only for a plan that was actually written. A failed plan keeps its earlier pairs.
- The write branch moved into `_apply_plan`. Its behaviour did not change.
- The existing test `test_failed_write_leaves_store_and_no_temp_files` passes unchanged. It still sees exactly one error line.

**Tests:**
- `test_failed_store_write_still_applies_removals_everywhere`: an insert into `eng` fails. The excluded meeting still leaves `eng` through the retry, the excluded meeting in `finance` leaves too, and the unreadable meeting keeps its rows. Both error lines are printed, and the exit code is 1.
- `test_failed_removal_retry_is_recorded_and_the_build_goes_on`: the retry also fails. Both errors are printed, the `eng` store is byte-identical to before, and `finance` is still written.

### WR-03: A person's `--exclude` is never applied to a meeting whose cache copy cannot be read

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/routing.py`, `src/mnv/build.py`, `tests/test_build_lifecycle.py`
**Commit:** 99f7311
**Applied fix:**
- The person-decision part of `_decide` moved into a new function, `_person_decision`. `_decide` still calls it first, so normal routing is unchanged.
- When `route_manifest` cannot read a file, the file stays in `run.unreadable`. This keeps its routing row and its error line. If the file has a person decision, `route_manifest` also stores that decision in the new field `RoutingRun.unreadable_decisions`. A person decision needs no file content.
- In `build.py`, the new helper `_unreadable_kept(run, name)` replaces the plain `run.unreadable` in the removals formula:
  - An unreadable file with no person decision keeps its rows everywhere. T-39-16 does not change.
  - A person exclusion, or a hold (a decision that names an unknown collection), removes the file from every store.
  - A person decision for collection X removes the file from every store except X. It is not inserted into X, because its content cannot be read.
- `removals` is computed before the `--collection` branch, so this also applies to stores outside `--collection`.
- The existing test `test_unreadable_cache_keeps_rows_and_exits_1` passes unchanged.

**Tests:**
- `test_person_exclusion_of_unreadable_file_removes_its_rows` runs 4 cases: an invalid-UTF-8 or a deleted cache copy, each with a full build or with `--collection finance`. In each case the rows leave `eng` on the first build. The second build has nothing left to remove. Both builds exit 1 with the `cannot read` line, and the routing row stays `exclude`.
- `test_person_move_of_unreadable_file_leaves_other_stores`: a person decision to `finance` removes the unreadable meeting from `eng`, and nothing is added to `finance`.
- Not covered by a test: the hold branch. That is a person decision that names a collection no longer configured. `_unreadable_kept` removes such a file from every store, as COL-003 requires for held files. The human verifier should check this branch.

### WR-04: Review-band pairs of a removed collection stay in `mnv review` forever

**Status:** fixed: requires human verification
**Files modified:** `src/mnv/build.py`, `README.md`, `tests/test_duplicates.py`, `tests/test_readme_collections.py`
**Commit:** 1b43de2
**Applied fix:**
- Every build deletes the `duplicate_pairs` rows of collections that are no longer configured. This runs right after `save_decisions`, before any store is written, so a store failure (WR-02) cannot skip it.
- It also runs with `--collection`. A pair of an unconfigured collection is never valid, and the manifest is not a store, so D-17 does not apply.
- The README sentence now reads "never embedded or stored in a configured collection". A new note says that `mnv build` ignores the folder of a removed collection with a warning. The folder keeps its meetings, held and excluded ones too, until the user deletes it.

**Tests:**
- `test_review_pairs_of_a_removed_collection_are_dropped`: `eng` is removed from the configuration. The build warns about `index/eng`, the pair leaves `duplicate_pairs`, and `mnv review` lists only the two held meetings.
- `test_readme_says_a_removed_collection_keeps_its_store`: checks that the README states this.

### WR-05: A person decision that is now a hold removes an unreadable file, but `mnv review` never lists it as held

**Found in:** iteration 2 re-review
**Files modified:** `src/mnv/routing.py`, `src/mnv/build.py`, `src/mnv/cli.py`, `tests/test_build_lifecycle.py`
**Commits:** 25c5f94 (test for the hold branch of WR-03), dd0ad5a (fix)
**Applied fix:** `save_decisions` now writes the person decision of an unreadable file as its routing row and keeps the stored date. The new `all_decisions(run)` helper feeds the `held: N` count and `mnv route --dry-run`. The test now also checks the routing row, the held count, `mnv review` and `mnv route --dry-run`. It failed with the new save step disabled. The iteration 3 re-review confirmed the fix for holds, exclusions, moves, `--collection` and removed files.

## Skipped Issues

### WR-01: A classify failure removes meetings that were already stored

**File:** `src/mnv/build.py:217`, `src/mnv/routing.py:93-100`
**Reason:** Declined. The proposed fix would conflict with the spec. It keeps the stored rows of a file whose routing row says `hold`. COL-003 says that held files "SHALL NOT be embedded, stored in a collection". The reviewer notes this conflict too. Reusing the earlier score decision instead would conflict with COL-002, which says a file without a confident score is held. The current behaviour meets the spec: the file is removed and the build exits 1. The cost is a full re-embed on the next good build.
**Follow-up idea (new ticket):** Decide in OpenSpec what a classify outage should do to stored meetings. Options include keeping the previous decision until classify answers, or refusing to apply score-based removals while classify fails. A spec change would need to come first.
**Original issue:** On a `ProviderError`, `_PreScore.decide` holds the file with basis `error`. The build then removes a meeting that an earlier build stored. One edit to a collection `description` while classify is down empties every store of its score-routed meetings.

## Verification

- After WR-05 (iteration 3), `uv run pytest` passed with 2004 tests (5 deselected) and `uv run ruff check .` was clean.

- Every fix was made and committed in an isolated git worktree under `.claude/worktrees/` (branch `gsd-reviewfix/39-*`). That branch was fast-forwarded into `harness/20261214-021519-9eace4/t99`, and then the worktree and its branch were removed.
- Each new test was run against the code before its fix and failed for the expected reason. After the fix, it passed.
- In the isolated worktree, after all three fixes, `uv run pytest` passed with 2003 tests (5 deselected) and `uv run ruff check .` was clean.
- After the fast-forward, the same gates were run again in the main checkout of branch `harness/20261214-021519-9eace4/t99`. `uv run pytest` passed with 2003 tests (5 deselected), and `uv run ruff check .` was clean. These numbers can be reproduced from that tree.
- WR-02 covers both failure causes the reviewer named. An embed provider error becomes a `StoreError` in `_write_collection`. A layer-build failure is raised as `StoreError` by `insert_meeting` (`src/mnv/store.py`).

---

_Fixed: 2026-12-14T13:02:45Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
