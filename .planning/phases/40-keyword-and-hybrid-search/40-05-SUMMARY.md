---
phase: 40-keyword-and-hybrid-search
plan: 05
subsystem: search
tags: [mnv-show, collections, duckdb, argparse, cli, read-only]

requires:
  - phase: 40-keyword-and-hybrid-search
    provides: "plans 40-01 and 40-04: StoreRef, open_find_store (guarded read-only, format check), resolve_stores, _field, _print_output, the two_collections fixture"
  - phase: 39-collections-routing-and-duplicates
    provides: "one store per configured collection at <index_dir>/<name>/layers.duckdb"
provides:
  - "`mnv.show.ShownMeeting(title, date, utterances)` and `show_meeting(stores, meeting_id)`"
  - "`mnv show <meeting_id> [--store DIR | --collection NAME] [--index-dir DIR]` (SEM-005, D-05, D-13)"
  - "tests/test_cli_show.py: SEM-005 tests, the find and show read-only proof and the show redaction check"
affects: [EVAL-003 gold files, MCP-008]

actuals:
  tokens: 3894
  tasks: 2
  commits: 6  # measured from the ledger: 3 task commits and 3 docs commits (SUMMARY, its escape fix-up, state)
plan_head_before: 339bbfd00d9814ae04f503a84515115e92410557
plan_head_after: 5d7234211a41a3f960997342d43d1880064e19f6

tech-stack:
  added: []
  patterns:
    - "A read command resolves its stores with resolve_stores and opens each with open_find_store inside closing(...), so it shares the format check and the guarded read-only connection of mnv find"

key-files:
  created:
    - src/mnv/show.py
    - tests/test_cli_show.py
  modified:
    - src/mnv/cli.py

key-decisions:
  - "mnv show returns the meeting from the first store, in collection name order, that holds the id; an id no store holds raises StoreError(unknown meeting id <id>), which main prints as one mnv: error: line with exit 1"
  - "The header line is <title>\\t<date or no date> (Assumption A11); title and date both pass through _field"
  - "The empty meeting id is not a usage error: it reaches show_meeting and exits 1 like any unknown id (SEM-005)"

patterns-established:
  - "Read-only proof: snapshot {relative path: bytes} of every file under the project before and after the commands and compare"

requirements-completed: [SEM-005]

coverage:
  - id: D1
    description: "mnv show 2026-11-10-product-review --store index prints the title and date, then 9 utterance lines numbered 1 to 9, each equal to the stored row; a second run prints the same output (ticket check 21)"
    requirement: SEM-005
    verification:
      - kind: integration
        ref: "tests/test_cli_show.py#test_sample_meeting_positions"
        status: pass
    human_judgment: false
  - id: D2
    description: "An unknown meeting id and the empty id each give one mnv: error: line naming the id, exit 1 and empty standard output"
    requirement: SEM-005
    verification:
      - kind: integration
        ref: "tests/test_cli_show.py#test_unknown_meeting_id"
        status: pass
    human_judgment: false
  - id: D3
    description: "With no store option, mnv show reads every configured collection (D-13); --collection reads only that one; an unconfigured name is one error line; --index-dir replaces the configured index_dir; --store with --collection is a usage error with exit 2 (D-05)"
    requirement: SEM-005
    verification:
      - kind: integration
        ref: "tests/test_cli_show.py#test_show_reads_every_configured_collection"
        status: pass
      - kind: integration
        ref: "tests/test_cli_show.py#test_show_store_and_collection_are_exclusive"
        status: pass
    human_judgment: false
  - id: D4
    description: "Untimed, speakerless lines print as --:--:-- and Unknown in position order; control characters, U+2028 and U+2029 print as spaces"
    requirement: SEM-005
    verification:
      - kind: integration
        ref: "tests/test_cli_show.py#test_show_untimed_and_cleaned_lines"
        status: pass
    human_judgment: false
  - id: D5
    description: "mnv find and mnv show change no file under the project, and mnv show output never shows a configured credential value"
    requirement: SEM-005
    verification:
      - kind: integration
        ref: "tests/test_cli_show.py#test_find_and_show_write_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_cli_show.py#test_show_output_redacts_credentials"
        status: pass
    human_judgment: false
  - id: D6
    description: "Phase gate (ticket check 23): the full suite and the milestone 5 eval thresholds pass"
    verification:
      - kind: integration
        ref: "uv run pytest"
        status: pass
      - kind: integration
        ref: "tests/test_eval.py#test_hash_thresholds"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-12-14
status: complete
---

# Phase 40 Plan 05: `mnv show` with utterance positions Summary

**`mnv show <meeting_id>` prints the meeting title and date, then one line per utterance as `<position> <hh:mm:ss or --:--:--> <speaker or Unknown>: <text>` in stored position order. It reads one store (`--store`), one collection (`--collection`) or every configured collection (D-13), on guarded read-only connections, with no embedder.**

## Performance

- **Duration:** about 5 min, plus 2.5 min for the full suite
- **Started:** 2026-12-14T16:29:03Z
- **Completed:** 2026-12-14T16:34:06Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- New module `src/mnv/show.py`. `show_meeting` opens each store through `open_find_store` inside `closing(...)`. It looks up the title and date with a bound `meeting_id`, then reads the utterances `ORDER BY position`. The SQL text is constant (T-40-15).
- `mnv show` subcommand in `src/mnv/cli.py`. `--store` and `--collection` form one exclusive group (D-05). `--index-dir` replaces the configured `index_dir`. `_run_show` cleans every free-text field with `_field` (T-40-16) and prints through `_print_output(secrets, ...)` (T-40-17).
- `tests/test_cli_show.py` has 7 tests (8 cases). They cover ticket checks 21 and 23 and both prohibitions: no credential in the output, and no file changed by `mnv find` or `mnv show` (T-40-19).

## Task Commits

1. **Task 1 (tracer): `mnv show --store` prints the 9 sample lines** - `fe8a542` (feat)
2. **Task 2: unknown ids, D-13, D-05, cleaned lines, read-only proof and the phase gate** - `2d3d3a8` (test) and `5d72342` (test, the `--index-dir` case). No production change was needed.

**Plan metadata:** in the docs commit that adds this SUMMARY.

## Tracer gate

The run is not in auto mode. `human_verify_mode` is `end-of-phase`, and the Task 1 verify is automated only. After the commit I re-ran the Task 1 verify, and 1 test passed. As a mutation check, I changed the utterance query to `ORDER BY position DESC`, and the test failed. Then I reverted it. I continued to Task 2 with no checkpoint.

## TDD and test discrimination

Task 2 is `tdd="true"`, but it had no honest RED. The Task 1 action, done as the plan states, already built every behaviour Task 2 tests (`_field`, `_print_output`, `resolve_stores`, the exclusive group and the unknown-id error). All 8 cases passed when they were first run. I did not weaken Task 1 to make a test fail. The tests are guard tests, committed as `test(40-05)` in `2d3d3a8`.

Instead, each test is proven by a mutation. I applied each mutation to the committed source and ran its target test. Then I reverted the file with `git checkout -- <file>` and confirmed the revert with `git diff --quiet`:

| Mutation | Target test | Result |
|---|---|---|
| `ORDER BY start_seconds` in place of `position` | test_show_untimed_and_cleaned_lines | 1 failed |
| `_field` removed from the utterance text | test_show_untimed_and_cleaned_lines | 1 failed |
| only the first configured collection read | test_show_reads_every_configured_collection | 1 failed |
| `sys.stdout.write` in place of `_print_output` | test_show_output_redacts_credentials | 1 failed |
| unknown id returns an empty meeting, no error | test_unknown_meeting_id | 2 failed |
| exclusive group replaced by two plain options | test_show_store_and_collection_are_exclusive | 1 failed |
| `show_meeting` writes a table through a read-write connection | test_find_and_show_write_nothing | 1 failed |
| `--index-dir` not passed to `resolve_stores` | test_show_reads_every_configured_collection | 1 failed (before `5d72342` all 8 cases stayed green) |

The first four rows are the mutations the plan names. The untimed transcript stores NULL for both start times, so `ORDER BY start_seconds` alone might keep insert order. For this reason, the test gives position 2 an earlier time (5 s) than the untimed position 1, and it still expects line 1 before line 2.

## Files Created/Modified
- `src/mnv/show.py` (new): `ShownMeeting` and `show_meeting`.
- `src/mnv/cli.py`: the `show` subparser, `_run_show`, the dispatch entry and the module docstring line for SEM-005.
- `tests/test_cli_show.py` (new): `test_sample_meeting_positions`, `test_unknown_meeting_id` (2 cases), `test_show_reads_every_configured_collection`, `test_show_store_and_collection_are_exclusive`, `test_show_untimed_and_cleaned_lines`, `test_find_and_show_write_nothing` and `test_show_output_redacts_credentials`.

## Decisions Made
- With several stores, `mnv show` returns the meeting from the first store, in name order, that holds the id (planner discretion; D-13 says at most one store matches).
- The header is `<title>\t<date or no date>` (Assumption A11). The date also passes through `_field`, as in `mnv find`, because it comes from the transcript.
- The empty id is not a usage error. It reaches `show_meeting` and gives the unknown-id line with exit 1, as the plan's truth requires.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Test discrimination] The untimed-order test gives position 2 an earlier time**
- **Found during:** Task 2
- **Issue:** Both paragraphs of `notes.txt` have no start time. A sort by `start_seconds` would tie, so the plan's mutation might not turn the test red.
- **Fix:** In the same write block that adds `\x1b`, U+2028 and U+2029, position 2 gets `start_seconds = 5`. The test expects `1 --:--:-- Unknown: ...` then `2 00:00:05 Ana Lee: ...`.
- **Files modified:** tests/test_cli_show.py
- **Verification:** the `ORDER BY start_seconds` mutation fails the test.
- **Committed in:** `2d3d3a8`

**2. [Rule 2 - Test discrimination] The D-05 test also asserts the argparse message**
- **Found during:** Task 2
- **Issue:** An unknown option also exits 2 with `usage: mnv show`, so exit code and stream alone cannot show the exclusive group exists.
- **Fix:** The test also asserts `argument --collection: not allowed with argument --store`, as 40-04 does for `mnv find`.
- **Files modified:** tests/test_cli_show.py
- **Committed in:** `2d3d3a8`

**3. [TDD gate] No RED commit for Task 2**
- **Found during:** Task 2
- **Issue:** The tracer task already built every Task 2 behaviour, so every new test passed when first run.
- **Fix:** I kept the tests as guard tests and proved each one with a mutation (table above). No production code changed in Task 2.
- **Committed in:** `2d3d3a8`

---

**4. [Rule 2 - Missing test] `--index-dir` on `mnv show` had no test**
- **Found during:** the final review, after the SUMMARY commit
- **Issue:** The plan's third truth names `--index-dir`, but no show test passed it. With `index_dir=args.index_dir` removed from `_run_show`, all 8 cases stayed green.
- **Fix:** `test_show_reads_every_configured_collection` now renames `index` to `other`. Without the option it expects one `mnv: error:` line naming `mnv build`, and with `--index-dir other` it expects the finance meeting. The pinned counts (3 and 7) are unchanged.
- **Files modified:** tests/test_cli_show.py
- **Verification:** the mutation now fails the test.
- **Committed in:** `5d72342`

---

**Total deviations:** 4 (3 test-only Rule 2 fixes, 1 TDD gate note)
**Impact on plan:** The tests are stricter than the plan asks. Production scope is unchanged.

## Issues Encountered
- The first write of the Task 2 tests turned the `\u2028` and `\u2029` escapes into raw characters in the source. I restored them as escape sequences before the commit, and the tests and ruff pass.

## Deferred Items
- None new.

## User Setup Required

None. No external service needs configuration.

## Next Phase Readiness
- All 5 plans of phase 40 are complete. The phase is ready for verification.
- Phase gate (ticket check 23): `uv run pytest` gave 2060 passed, 5 deselected (2052 before this plan). `tests/test_eval.py::test_hash_thresholds` passed. `tests/test_no_local_paths.py` passed. `uv run ruff check .` passed.
- `pyproject.toml`, `uv.lock` and `openspec/` are unchanged since the plan base `339bbfd`.

## Self-Check: PASSED
- FOUND: src/mnv/show.py, src/mnv/cli.py, tests/test_cli_show.py
- FOUND commits: fe8a542, 2d3d3a8, 5d72342 (measured from the ledger: 6 commits from `339bbfd` to `5d72342`, 3 of them docs commits)
- Task 1 acceptance: the verify gave 1 passed. `add_parser("show"` count is 1. `def show_meeting` count is 1. `tests/test_cli_find.py tests/test_find.py` gave 46 passed. Ruff passed.
- After `5d72342`: `tests/test_cli_show.py` gave 8 passed, ruff passed and `tests/test_no_local_paths.py` passed.
- Task 2 acceptance: the six-test verify gave 7 passed. The unknown-id and D-13 pair gave 3 passed. Full suite, eval thresholds, local paths and ruff all passed.
- Plan verification: `uv run pytest tests/test_cli_show.py tests/test_cli_find.py tests/test_find.py -q` gave 54 passed.

---
*Phase: 40-keyword-and-hybrid-search*
*Completed: 2026-12-14*
