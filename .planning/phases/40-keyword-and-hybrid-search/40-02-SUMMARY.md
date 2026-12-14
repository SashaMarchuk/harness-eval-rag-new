---
phase: 40-keyword-and-hybrid-search
plan: 02
subsystem: testing
tags: [semantic-search, windows, configuration, readme, docs-test]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: format-2 store with the windows table, built by mnv ingest
  - phase: 39-collections-routing-and-duplicates
    provides: index_dir, collections, routing and duplicates keys in src/mnv/config.py
provides:
  - "tests/test_cli_semantic.py::test_no_windows_on_format_2_store (SEM-001 No windows)"
  - "README `## Configuration` rows for index_dir, collections, routing.rules and its conditions and actions, routing.classify_threshold and the duplicates keys"
  - "tests/test_config_docs.py::test_readme_configuration_table_matches_loader covers those rows with loader-derived defaults"
affects: [40-03, 40-04, 40-05, mnv semantic, README configuration table]

actuals:
  tokens: 1755
  tasks: 2
  commits: 2
plan_head_before: 68a634ea9ee613116e718ddf46980d1e909c5b09
plan_head_after: 7c33b702a74540fc181525a99f19c7d950d8e74f

tech-stack:
  added: []
  patterns:
    - "A guard test first proves its precondition (format 2, at least one window) inside a read-only connection that closes before any main call"
    - "README table rows for list-shaped keys use a literal `[]` path segment (`routing.rules[].<name>`) and are built in the docs test by looping over the loader tuples"

key-files:
  created: []
  modified:
    - tests/test_cli_semantic.py
    - README.md
    - tests/test_config_docs.py

key-decisions:
  - "Rule conditions and actions get one README row each (routing.rules[].<name>, 'At least one condition' / 'Exactly one action'), per plan assumption A7 decided against the research suggestion"
  - "The docs test asserts defaults.routing == RoutingConfig() and defaults.duplicates == DuplicateSettings() before deriving rows, so a loader default change and a dataclass default change both fail it"

patterns-established:
  - "Guard (non red-first) tests record a named source mutation that turns them red, reverted before commit"

requirements-completed: [SEM-001, CFG-001]

coverage:
  - id: D1
    description: "mnv semantic \"status\" with the default layer and each --layer value prints no window line and no #w id on a format-2 store that holds windows; a second run prints identical output (ticket check 7)"
    requirement: SEM-001
    verification:
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_no_windows_on_format_2_store"
        status: pass
    human_judgment: false
  - id: D2
    description: "The existing SEM-001 scenarios pass unchanged: Result lines, batch job line, Meetings only, store's embedder, No store, Bad arguments (ticket checks 1 to 6)"
    requirement: SEM-001
    verification:
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_result_fields"
        status: pass
      - kind: e2e
        ref: "tests/test_cli_semantic.py#test_batch_job_console"
        status: pass
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_meeting_sample_in_custom_store"
        status: pass
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_stored_hash_overrides_environment"
        status: pass
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_missing_store"
        status: pass
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_invalid_arguments_before_store"
        status: pass
    human_judgment: false
  - id: D3
    description: "mnv eval keeps the milestone 5 thresholds on the format-2 store (eval part of ticket check 23)"
    requirement: SEM-001
    verification:
      - kind: integration
        ref: "tests/test_eval.py#test_hash_thresholds"
        status: pass
    human_judgment: false
  - id: D4
    description: "The README configuration table lists every key the loader accepts, this milestone's included, with defaults the docs test reads from the loader (ticket check 22)"
    requirement: CFG-001
    verification:
      - kind: unit
        ref: "tests/test_config_docs.py#test_readme_configuration_table_matches_loader"
        status: pass
      - kind: integration
        ref: "tests/test_readme_collections.py"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-12-14
status: complete
---

# Phase 40 Plan 02: SEM-001 No windows guard and README configuration keys Summary

**A format-2 guard test proves `mnv semantic` never returns windows, and the README configuration table now lists the collections, routing and duplicates keys, with each default checked against the loader.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-14T15:52:01Z
- **Completed:** 2026-12-14T15:56:55Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- `test_no_windows_on_format_2_store` first checks that the store is format 2 and holds at least one window. It then runs `mnv semantic "status"` with the default layer and with `--layer utterance|segment|meeting|all --limit 20`. No line has layer `window`, and no id contains `#w`. Two runs print identical output.
- The six existing SEM-001 scenario tests and `tests/test_eval.py::test_hash_thresholds` pass unchanged (14 passed on the plan's verify command).
- The README table gains 16 rows: `index_dir`, `collections`, `collections.<name>.description`, `routing.rules`, five `routing.rules[].<condition>` rows, three `routing.rules[].<action>` rows, `routing.classify_threshold` and three `duplicates.*` rows. One sentence above the table explains the rule shape.
- `test_readme_configuration_table_matches_loader` builds every new expected row from `INDEX_DIR_DEFAULT`, `CLASSIFY_THRESHOLD_DEFAULT`, `RULE_CONDITIONS`, `RULE_ACTIONS`, `RoutingConfig()` and `DuplicateSettings()`.

## Task Commits

1. **Task 1: Tracer, SEM-001 "No windows" end to end** - `7cc8d20` (test)
2. **Task 2: README configuration rows checked against the loader** - `7c33b70` (docs)

## Files Created/Modified
- `tests/test_cli_semantic.py` - new test `test_no_windows_on_format_2_store`.
- `README.md` - 16 new rows under `## Configuration` and one sentence on rule shape.
- `tests/test_config_docs.py` - six new loader imports and the loader-derived expectations for the new rows.

## Mutation checks (discrimination evidence)
- **Task 1, first run:** a `window` entry was added to `semantic._PROJECTIONS` with a NULL label. The test went red, but at `assert main(args) == 0`: the NULL label made the command fail, not the window assertion. This run did not prove the guard on a printed window line, so it was repeated.
- **Task 1, second run:** the `window` entry used `header` as its label, so window lines actually printed. The test went red on `assert 'window' in {'meeting', 'segment', 'utterance'}` with the line `5	window	2026-11-17-incident-retro#w0001	...`. `src/mnv/semantic.py` was restored with `git checkout -- src/mnv/semantic.py`, and the test passed again.
- **Task 2:** README `routing.classify_threshold` changed to `0.9` made the docs test fail. Deleting the `routing.rules[].hold` row also made it fail. The README was restored from a scratch copy before the commit.

## Decisions Made
- One row per rule condition and per rule action (plan assumption A7, decided by the planner against the research suggestion). The presence texts are `At least one condition` and `Exactly one action`.
- The docs test compares `defaults.routing` with `RoutingConfig()` and `defaults.duplicates` with `DuplicateSettings()`, and `defaults.index_dir` with `INDEX_DIR_DEFAULT`. A changed default in either place then fails the test.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- The first mutation run for Task 1 failed for the wrong reason (see Mutation checks). A second run with a printable label confirmed the guard.

## Verification
- Plan verify, Task 1: 14 passed (`test_no_windows_on_format_2_store`, `test_result_fields` x3, `test_batch_job_console`, `test_meeting_sample_in_custom_store`, `test_stored_hash_overrides_environment`, `test_missing_store`, `test_invalid_arguments_before_store` x5, `test_hash_thresholds`).
- Plan verify, Task 2: `tests/test_config_docs.py tests/test_readme_collections.py` 13 passed. `tests/test_readme_collections.py tests/test_no_local_paths.py` 6 passed.
- Acceptance greps: `grep -c '"window"' src/mnv/semantic.py` = 0. The `index_dir` row = 1, the `duplicates.source_priority` row = 1, `CLASSIFY_THRESHOLD_DEFAULT|RoutingConfig()` = 3, `RULE_CONDITIONS` = 2.
- Full suite: `uv run pytest` 2018 passed, 5 deselected. `uv run ruff check .` all checks passed.
- `src/mnv/semantic.py`, `src/mnv/find.py`, `src/mnv/cli.py` and `tests/test_find.py` were not changed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- SEM-001 and CFG-001 ticket checks 1 to 7 and 22 are pinned by named tests. Ready for 40-03.

## State Updates
- `requirements.mark-complete` checked SEM-001 in `.planning/REQUIREMENTS.md`. CFG-001 is `not_found` there. It is a current requirement in `openspec/specs/providers/spec.md` and not in this milestone's delta specs, so REQUIREMENTS.md has no entry for it. That is expected, and no entry was added.
- `roadmap.update-plan-progress 40` reported no change needed: ROADMAP.md has no per-plan progress table for phase 40.

---
*Phase: 40-keyword-and-hybrid-search*
*Completed: 2026-12-14*

## Self-Check: PASSED
- Files: `tests/test_cli_semantic.py`, `README.md`, `tests/test_config_docs.py` and this SUMMARY exist.
- Commits on this branch: `7cc8d20` (Task 1), `7c33b70` (Task 2), `f5bd194` (SUMMARY).
