---
phase: 39-collections-routing-and-duplicates
plan: 06
subsystem: build
tags: [duplicates, collections, build, review, jaccard, union-find]

requires:
  - phase: 39-01
    provides: "mnv build with one store per collection, duplicate_pairs table"
  - phase: 39-02
    provides: "DuplicateSettings on Config.duplicates"
  - phase: 39-03
    provides: "full and removal-only plans, copy-modify-swap store writes"
  - phase: 39-04
    provides: "mnv review listing held files"
provides:
  - "src/mnv/duplicates.py: normalized_text, text_hash, word_shingles, jaccard, meeting_duration, DuplicateMember, Links, find_links"
  - "mnv build keeps meetings.duplicate_of up to date per collection, including removal-only rewrites"
  - "mnv build replaces a collection's duplicate_pairs rows once the collection is handled"
  - "mnv review lists review-band pairs after the held files"
affects: [phase-40]

actuals:
  tokens: 10000
  tasks: 3
  commits: 6
plan_head_before: 67f2b9bd99b28fce8ed97c8cfd86735306272ab6
plan_head_after: bc884e31181310a45d2cab49ab09c5f7dc9de801

tech-stack:
  added: []
  patterns:
    - "Duplicate detection is pure (stdlib only) and gets one collection's members at a time"
    - "A link-only change rewrites the store with one UPDATE of duplicate_of; no other row is touched and the embedder is not loaded"

key-files:
  created:
    - src/mnv/duplicates.py
    - tests/test_duplicates.py
  modified:
    - src/mnv/build.py
    - src/mnv/review.py

key-decisions:
  - "Review-band pairs are filtered after every union, so a pair inside one linked group is never listed (A9)"
  - "A removal-only plan links only the meetings it keeps (stored and still routed there); it never adds a meeting"
  - "In a removal-only rewrite a relinked meeting prints only its link line, not an unchanged line, as removal-only output lists only what changed"
  - "Unreadable stored meetings keep their stored duplicate_of and take no part in detection"

patterns-established:
  - "Build lines for links: `<id>: duplicate of <primary>` when set or changed, `<id>: not a duplicate` when cleared"

# Not ticked: the orchestrator marks requirements when the phase is verified.
requirements-completed: []

coverage:
  - id: D1
    description: "An exact copy with CRLF in two sources routed to one collection is linked; both are stored"
    requirement: COL-004
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_exact_copy_with_crlf_is_linked"
        status: pass
    human_judgment: false
  - id: D2
    description: "Normalized text ignores case, width and whitespace (D-10)"
    requirement: COL-004
    verification:
      - kind: unit
        ref: "tests/test_duplicates.py#test_normalized_text_ignores_case_width_and_spacing"
        status: pass
    human_judgment: false
  - id: D3
    description: "A 600-word meeting and its every-10th-word copy (about 0.54) are linked"
    requirement: COL-004
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_second_transcription_is_linked"
        status: pass
    human_judgment: false
  - id: D4
    description: "An every-7th-word copy (about 0.40) is not linked, and mnv review lists it with similarity 0.40"
    requirement: COL-004
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_review_band_pair_is_listed_not_linked"
        status: pass
    human_judgment: false
  - id: D5
    description: "Two different meetings on one day are not linked and not listed"
    requirement: COL-004
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_two_meetings_on_one_day_are_not_linked"
        status: pass
    human_judgment: false
  - id: D6
    description: "The Jaccard path needs equal known dates and known durations within 10 percent; the exact path has no guard (D-11)"
    requirement: COL-004
    verification:
      - kind: unit
        ref: "tests/test_duplicates.py#test_jaccard_path_needs_equal_known_dates_and_close_durations"
        status: pass
      - kind: unit
        ref: "tests/test_duplicates.py#test_word_shingle_jaccard_matches_design_d4"
        status: pass
    human_judgment: false
  - id: D7
    description: "source_priority picks the primary; a priority change flips it and changes only duplicate_of"
    requirement: COL-005
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_source_priority_chooses_primary"
        status: pass
      - kind: unit
        ref: "tests/test_duplicates.py#test_unlisted_sources_then_first_sync_then_id_break_ties"
        status: pass
    human_judgment: false
  - id: D8
    description: "A removed primary promotes the next meeting; its other rows and embeddings stay equal (D-13)"
    requirement: COL-005
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_removed_primary_promotes_next_without_touching_content"
        status: pass
      - kind: integration
        ref: "tests/test_duplicates.py#test_removal_only_rewrite_promotes_the_next_primary"
        status: pass
    human_judgment: false
  - id: D10
    description: "Review-band pairs are replaced on every build, also when the store is not written; a stored link that still holds rewrites nothing (D-16)"
    requirement: COL-004
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_review_pairs_are_replaced_when_the_store_is_not_written"
        status: pass
      - kind: integration
        ref: "tests/test_duplicates.py#test_unchanged_linked_group_is_not_rewritten"
        status: pass
    human_judgment: false
  - id: D9
    description: "Copies in two collections are never linked; links are transitive and pairs inside a group are not listed"
    requirement: COL-005
    verification:
      - kind: integration
        ref: "tests/test_duplicates.py#test_copies_in_two_collections_are_never_linked"
        status: pass
      - kind: integration
        ref: "tests/test_duplicates.py#test_links_are_transitive_and_pairs_inside_a_group_are_not_listed"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 06: Duplicates and primaries Summary

**`mnv build` now links duplicate recordings inside each collection. Exact copies link by a normalized-text SHA-256. Second transcriptions link by word 3-shingle Jaccard on the same date. Each group gets one primary by source priority, then first sync, then id. `mnv review` lists pairs that are only probably the same.**

## Performance

- **Duration:** about 10 min
- **Started:** 2026-12-14T12:16:37Z
- **Completed:** 2026-12-14T12:26:00Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- New module `src/mnv/duplicates.py` (stdlib only). `find_links` hashes the NFKC, case-folded, whitespace-collapsed utterance text (D-10). It compares word 3-shingles only inside same-date buckets, with the 10 percent guard when both durations are known (D-11). Groups come from union-find. The primary has the smallest `(priority index, first_sync, meeting_id)` (COL-005).
- `mnv build` runs `find_links` once per collection, with that collection's members only. A new meeting is inserted with its `duplicate_of`. An unchanged meeting whose target changed gets one `UPDATE meetings SET duplicate_of`. That change alone makes the store be written; the embedder is not loaded for it.
- A removal-only rewrite (`mnv build --collection NAME`) also updates the links of the meetings it keeps. So no meeting points at a primary that left the store.
- After each collection is handled, its `duplicate_pairs` rows are replaced in one `BEGIN IMMEDIATE` transaction.
- `mnv review` prints `<a>\t<collection>\tpossible duplicate of <b>\tsimilarity 0.40` after the held lines. `nothing to review` still prints when there is nothing.

## Task Commits

1. **Task 1 (tracer): exact copy with CRLF linked by build**: `6d7f0a4` (feat)
2. **Task 2: review band and date/duration guards**: `c55e677` (test, RED), `3b2a3db` (feat, GREEN)
3. **Task 3: primaries, promotion and collection isolation**: `df1cc62` (test), `bc884e3` (test, added after review)
4. **Plan metadata**: `1a3b046` (docs)

## Tracer Gate

After the Task 1 commit, `uv run pytest tests/test_duplicates.py -q` ran again and passed. The full suite also passed in the background at that point. Task 2 then went ahead.

## TDD Gate Compliance

- **Task 2 RED:** `test_review_band_pair_is_listed_not_linked` failed on the planned assertion. `mnv review` printed `nothing to review`, not the pair line. The classifier ran on the JUnit report and returned `RED_EVIDENCE_OK` (`target_test_failed`). The record's `runStartedAt` was derived from the report's modification time minus 5 seconds, not captured when the run started. Semantic check: the target ran and failed because `review_lines` did not read `duplicate_pairs` yet. The other four Task 2 tests passed at RED, because Task 1 had already built `find_links` and the build step.
- **Task 2 GREEN:** `review.py` pair lines, commit `3b2a3db`.
- **Task 3:** On the first run, two tests failed on test setup only: a wrong id order assumption and a missing `notes` folder. After those test fixes, all six passed against the Task 1 code, because Task 1 had built the behavior. So there is no RED or GREEN commit. To prove the tests can fail, temporary mutations were applied and then undone with `git checkout -- <file>`:
  - Removal-only plans skip relinks: `test_removal_only_rewrite_promotes_the_next_primary` fails.
  - `source_priority` ignored: `test_source_priority_chooses_primary` and the tie-break unit fail.
  - No A9 filter: `test_links_are_transitive_and_pairs_inside_a_group_are_not_listed` fails.
  - A link-only change does not write the store: `test_source_priority_chooses_primary` fails.
  - `first_sync` ignored: the tie-break unit fails.
  - Links over all files, not one collection: `test_copies_in_two_collections_are_never_linked` and the review-band test fail.
  - Dropping union-find path compression changes no behavior, so its survival tells nothing.
- **Review follow-up (`bc884e3`):** two more tests. One checks that pairs are replaced when the store is not written. The other checks that a stored link that still holds rewrites nothing. Both passed at once. Three mutations each make a test fail: pairs saved only on a write, no `DELETE` before the insert, and relinking every linked meeting.

## Verification

- `uv run pytest` at `bc884e3`: 1994 passed, 5 deselected (the `model` tests).
- `uv run ruff check .`: all checks passed.
- `uv run pytest tests/test_build.py tests/test_build_lifecycle.py tests/test_build_concurrency.py tests/test_cli_route_review.py tests/test_duplicates.py -q`: 46 passed.

## Files Created/Modified

- `src/mnv/duplicates.py`: new, duplicate detection and primary choice
- `src/mnv/build.py`: `_Plan` holds links, stored links and relinks; `_links`, `_relinks`, `_link_line`, `_save_pairs`; the manifest is reopened for the pair writes
- `src/mnv/review.py`: pair lines through `format_line`
- `tests/test_duplicates.py`: 15 tests with `synthetic_words`, `replace_every` and `write_meeting` helpers

## Deviations from Plan

### Test-side fixes during the work

**1. [Rule 1 - Bug] Test helper gave a known duration where an unknown one was meant**
- **Found during:** Task 2
- **Issue:** `_transcript(last_start=None)` kept time 0 on the first utterance, so the duration was 0, not unknown.
- **Fix:** The first utterance is untimed when `last_start` is None.
- **Files modified:** tests/test_duplicates.py
- **Commit:** `c55e677`

**2. [Rule 1 - Bug] Wrong id order assumption in the priority test**
- **Found during:** Task 3
- **Issue:** The `notes` source syncs first, so its meeting gets the plain slug and the recorder copy gets the clash suffix. The test assumed the opposite.
- **Fix:** The assumption was removed. The priority flip in the same test proves that the priority decides, since ids and first syncs stay the same.
- **Files modified:** tests/test_duplicates.py
- **Commit:** `df1cc62`

**3. [Rule 3 - Blocking] Missing source folder in the transitive test**
- **Found during:** Task 3
- **Issue:** The test wrote only `recorder` files, so `mnv sync` failed on the missing `notes` folder.
- **Fix:** The test creates an empty `notes` folder.
- **Files modified:** tests/test_duplicates.py
- **Commit:** `df1cc62`

**4. [Rule 2 - Missing test] Pair replacement without a store write and the linked no-op**
- **Found during:** review after Task 3
- **Issue:** No test covered pairs being replaced on a build that writes no store, or D-16 once a `duplicate_of` is stored.
- **Fix:** Two tests were added. No production change was needed.
- **Files modified:** tests/test_duplicates.py
- **Commit:** `bc884e3`

No production deviation. A removal-only plan with no removals still skips the link step, as the plan says.

## Issues Encountered

None. No existing test had two identical meetings in one collection, so no earlier assertion changed.

## Known Stubs

None. Search does not read `duplicate_of` yet. Phase 40 adds `--include-duplicates` (SEM-004), as the plan states.

## Threat Flags

None. No new network endpoint or file access. Pair lines go through `format_line` (T-39-28). Links are computed per collection (T-39-25).

## Next Phase Readiness

- Phase 40 search can filter on `meetings.duplicate_of IS NULL` and add `--include-duplicates`.
- No command resolves a review pair in this phase (D-12, deferred).

## Self-Check: PASSED

- Files found: `src/mnv/duplicates.py`, `src/mnv/build.py`, `src/mnv/review.py`, `tests/test_duplicates.py`, this SUMMARY.
- Commits found: `6d7f0a4`, `c55e677`, `3b2a3db`, `df1cc62`, `1a3b046`, `bc884e3`.
