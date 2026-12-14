---
phase: 39-collections-routing-and-duplicates
plan: 03
subsystem: database
tags: [duckdb, collections, build, privacy-gate, atomic-swap, lifecycle]

requires:
  - phase: 39-01
    provides: "mnv build, _Plan, _write_collection (copy, modify, os.replace), RoutingRun.unreadable"
  - phase: 39-08
    provides: "tests/test_build_concurrency.py, which must stay green"
provides:
  - "Removal-only plans: `mnv build --collection NAME` clears held, excluded, moved and removed meetings from every other existing store, with no embedder load (resolution 1, D-17)"
  - "Unreadable cache files never enter a removal set; their rows stay where they are (T-39-16)"
  - "D-18 warning `<index_dir>/<name> is not a configured collection; ignored` for stray folders under index_dir"
  - "tests/test_build_lifecycle.py: 13 tests for D-17, resolution 1, resolution 8, D-18, STO-002 and the failure paths"
affects: [39-05, 39-07, phase-40]

estimate:
  tokens: 60000
  tasks: 3
actuals:
  tokens: 5372
  tasks: 3
  commits: 6
plan_head_before: 104ec543bfdfba037e607f814cf565dc8b0dc045
plan_head_after: 2103667c3128382a78a79cab82667540e7efb5f3

tech-stack:
  added: []
  patterns:
    - "Removal-only plan: `_Plan(removal_only=True)` with `order = sorted(removals)` reuses `_write_collection`, so it prints only `removed` lines and `saved:`"
    - "Fault injection at the module boundary (`monkeypatch.setattr(mnv.build, \"insert_meeting\", ...)`), no test hook in production code"

key-files:
  created:
    - tests/test_build_lifecycle.py
  modified:
    - src/mnv/build.py

key-decisions:
  - "A removal-only plan prints no `truncated inputs:` line: it embeds nothing, and the plan lists only `removed` lines and `saved:` for it"
  - "With `--collection`, a configured collection that has no store gets no plan and no `no meetings` line: only the named collection is built"
  - "D-18 warnings are collected after the lock and before the identity checks; a build that then fails with an error does not print them"

patterns-established:
  - "Unconfigured folders under index_dir are listed with `iterdir`, never opened"

requirements-completed: []

coverage:
  - id: D1
    description: "`--collection eng` removes moved, excluded and held meetings from finance in every table, terms included, and keeps f1 intact"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_build_lifecycle.py#test_build_one_collection_removes_moved_held_and_excluded_meetings_elsewhere"
        status: pass
    human_judgment: false
  - id: D2
    description: "Outside `--collection` a new meeting is not added, a changed one keeps its old rows, and the store is not rewritten"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_lifecycle.py#test_build_one_collection_adds_nothing_elsewhere"
        status: pass
    human_judgment: false
  - id: D3
    description: "Unknown `--collection` is one error line, no index folder and no routing row"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_lifecycle.py#test_build_unknown_collection_is_one_error_line"
        status: pass
    human_judgment: false
  - id: D4
    description: "Failure paths change nothing: unreadable cache, embedder mismatch, injected write failure, stale WAL, embed role off"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_lifecycle.py (5 tests, unreadable parametrized twice)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Removed source file leaves its store and routing row; empty collection gets no folder; stray index folder warned once; no collections is an error"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_lifecycle.py (4 tests)"
        status: pass
    human_judgment: false

duration: 9min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 03: Build lifecycle Summary

**`mnv build --collection NAME` now clears held, excluded, moved and removed meetings from every other store through a removal-only copy and swap with no embedder load. Unreadable cache files keep their rows. Stray folders under `index_dir` get one warning each.**

## Performance

- **Duration:** about 9 min (2026-12-14T11:42:22Z to 11:51Z)
- **Tasks:** 3 (1 tracer, 2 TDD)
- **Files modified:** 2 (1 created, 1 modified)

## Accomplishments

- **Resolution 1 (COL-003 privacy gate).** With `--collection eng`, every other configured collection that has a store gets a removal-only plan. Its removals are stored meetings whose current decision is not that collection, minus unreadable ones. A plan with removals is rewritten through `_write_collection`: unlink tmp and tmp.wal, copy, `delete_meeting`, commit, `CHECKPOINT`, `os.replace`. A plan without removals prints and writes nothing.
- **T-39-16.** `run.unreadable` is subtracted from the removals of every plan. Plan 39-01 left this gap open; it is now closed. An unreadable meeting prints `<id>: unchanged` in its collection, keeps its rows and routing row, and the build exits 1.
- **D-18.** After the lock is taken, every folder under `index_dir` that is not a dot folder and not a configured collection gets the warning `index/<name> is not a configured collection; ignored`, in name order. The folder is never opened.
- **Tests.** The new `tests/test_build_lifecycle.py` pins D-17, resolution 1, resolution 8, D-18, STO-002 through build, the write failure (D-16), the stale WAL (Pitfall 2), embed role off, no collections, and removed source files.

## Task Commits

1. **Task 1 (tracer): `--collection` clears other stores.** `ae2d4a6` (feat)
2. **Task 2: failure paths change nothing.** `5060842` (test)
3. **Task 3: removed files, empty collections, unconfigured folders.** RED `faeecd6` (test), GREEN `b8d1185` (feat)
4. **Test hardening after review.** `2103667` (test). The resolution 1 test now also checks the `terms` table through `term_docs` items: the removed meetings' items leave it, and f1's items stay.

The measured `commits: 6` also counts the first docs commit `3e7c2fe`.

## Files Created/Modified

- `src/mnv/build.py`: `_Plan.removal_only`; plans for all configured names, with removal-only plans outside `--collection`; unreadable ids left out of every removal set; D-18 warnings.
- `tests/test_build_lifecycle.py`: 13 tests (12 functions, the unreadable test parametrized on invalid UTF-8 and a deleted cache file).

## Decisions Made

- A removal-only plan does not append `truncated inputs:` even with an openai embedder. It embeds nothing, and the plan lists only `removed` lines and `saved:` for it.
- With `--collection`, a configured collection that has no store gets no plan, so it prints no `no meetings` line.
- Warnings are collected inside `_build_locked`. If a later step raises (for example, an embedder mismatch), the build prints only the error line. The STO-002 test asserts that one line.

## Deviations from Plan

None. The plan was executed as written.

## TDD Gate Compliance

- **Task 2 (`tdd="true"`): unexpected green, investigated.** All five new tests passed on the first run. The paths already existed: the unreadable exclusion came from Task 1, as the plan's Task 1 step 1 directs, and the rest came from plan 39-01. The plan says to fix `build.py` only "where a test shows a gap", and no test did. A mutation check proved that each test bites. Each mutation below was applied to a copy of `build.py`, and the named tests then failed:
  - Unreadable exclusion removed: 2 of the unreadable tests failed.
  - tmp and WAL unlink before the copy removed: the stale-WAL test failed.
  - Cleanup on failure removed: the write-failure test failed.
  - Identity check skipped: the mismatch test failed.
  - The embed-off error replaced by `pass`: the embed-role test failed.
  The committed `build.py` was restored, and all tests passed again. No `feat` commit follows `5060842`, because no production change was needed.
- **Task 3 RED (`faeecd6`):** `test_unconfigured_folder_is_warned_once_and_left_alone` failed on the planned assertion. `(0, [])` was not `(0, ["mnv: warning: index/old is not a configured collection; ignored"])`. `gsd_run check tdd-red-evidence` on the JUnit XML record returned `RED_EVIDENCE_OK` (`target_test_failed`, 1 test, 1 fail). Semantic assessment: the target ran, and it failed for the intended reason, which is that no D-18 warning exists yet. The other three Task 3 tests pin plan 39-01 behaviour and were green, as the plan states ("the removed-file and `no meetings` paths come from plan 39-01 and are pinned here").
- **Task 3 GREEN (`b8d1185`):** the warning list was added, and all 13 lifecycle tests pass.
- **Task 1 (tracer):** against the pre-change `build.py`, the resolution 1 test failed and the other two passed (they pin existing D-17 behaviour). The tracer gate re-ran `<verify>` green before Task 2.

## Issues Encountered

None. The full suite passed on the first run: 1966 passed, 5 deselected. `uv run ruff check .` passed.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. T-39-13 is mitigated by the removal-only rewrite. T-39-14 and T-39-15 are pinned by the write-failure and stale-WAL tests. T-39-16 is mitigated by the unreadable exclusion. T-39-17 holds because unconfigured folders are only listed. T-39-SC: no package was installed.

## Next Phase Readiness

- Plans 39-05 and 39-07 do not touch `src/mnv/build.py` or `tests/test_build_lifecycle.py`.
- The open item in `deferred-items.md` from plan 39-04 (removed held files stay in `mnv review` until the next routing run) is unchanged by this plan.

## Self-Check: PASSED

- Files found: src/mnv/build.py, tests/test_build_lifecycle.py
- Commits found in HEAD history: ae2d4a6, 5060842, faeecd6, b8d1185, 3e7c2fe, 2103667
