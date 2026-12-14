---
phase: 39-collections-routing-and-duplicates
plan: 08
subsystem: build
tags: [collections, build, concurrency, duckdb, flock, os-replace, subprocess]
status: complete

requires:
  - phase: 39-01
    provides: "mnv.build (LOCK_FILE, BuildError, copy-then-os.replace swap), mnv build CLI"
provides:
  - "tests/test_build_concurrency.py: COL-006 'Readers are never blocked' and 'One build at a time' proven against real processes"
affects: [39-03, 39-06]

actuals:
  tokens: 1840
  tasks: 2
  commits: 2
plan_head_before: 0e4c62f5f95e4f2a700d6ec2df0ba2b9c8114424
plan_head_after: 310513224644c0e2ab0fd375ac4ab37b0c3205dc

tech-stack:
  added: []
  patterns:
    - "A helper subprocess (`sys.executable -c`) prints with flush=True; the test reads it through select with a timeout, so a silent helper fails the test instead of hanging it"
    - "Every helper process is ended by its own Popen handle in `finally` (kill only if still running, then wait and close pipes); no stop by name"
    - "The build is paused at its swap by `monkeypatch.setattr(os, \"replace\", wrapper)` in the test process; the wrapper only records and then calls the real os.replace"
    - "The test process opens no DuckDB connection to a live store: store bytes are compared with read_bytes, counts come from subprocesses (Pitfall 1)"

key-files:
  created:
    - tests/test_build_concurrency.py
  modified: []

key-decisions:
  - "src/mnv/build.py is unchanged: no test exposed a defect in the plan 39-01 swap or lock"
  - "The lock test runs `mnv sync` first, so the manifest exists with a file and the 'no routing row' check means something"
  - "The swap test asserts the os.replace wrapper fired exactly once, so the test cannot pass when no swap happens"

patterns-established:
  - "Concurrency tests against real processes: holder or locker subprocess plus an in-process main([...]) call"

requirements-completed: []

coverage:
  - id: D1
    description: "A read-only holder process reads 1 meeting before and after a build that adds a second; the build exits 0; a fresh process reads 2"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_concurrency.py#test_reader_keeps_old_store_while_build_swaps"
        status: pass
    human_judgment: false
  - id: D2
    description: "A second `mnv build` started at the first build's swap exits 1 with one stderr line, empty stdout, and changes no routing row and no store byte"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_concurrency.py#test_second_build_exits_while_first_holds_the_lock"
        status: pass
    human_judgment: false
  - id: D3
    description: "While a helper holds flock on index/.build.lock, `mnv build` exits 1 with `mnv: error: a build is running`, writes no routing row and creates no index/eng; after the helper exits, the build exits 0"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build_concurrency.py#test_build_refuses_while_lock_file_is_held"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-12-14
---

# Phase 39 Plan 08: Build concurrency tests Summary

**Three real-process tests prove design D2: a read-only reader keeps the old eng store through an `os.replace` swap, and a second `mnv build` stops at the `index/.build.lock` flock without changing anything.**

## Performance

- **Duration:** about 6 min
- **Started:** 2026-12-14T11:31:32Z
- **Completed:** 2026-12-14T11:37:15Z
- **Tasks:** 2
- **Files modified:** 1 (created)

## Accomplishments

- `test_reader_keeps_old_store_while_build_swaps`: a holder subprocess keeps a read-only DuckDB connection to `index/eng/layers.duckdb`. It reads 1 meeting before and after an in-process `mnv build` that adds a second meeting. A fresh subprocess then reads 2 (COL-006 "Readers are never blocked", D-16).
- `test_second_build_exits_while_first_holds_the_lock`: a wrapper on `os.replace` runs the installed `mnv build` as a subprocess at the moment the first build swaps `layers.duckdb`. The second build exits 1 with exactly `mnv: error: a build is running`, prints nothing on stdout, and leaves the `routing` rows and the store bytes unchanged (D-15).
- `test_build_refuses_while_lock_file_is_held`: a helper process holds `fcntl.flock` on `index/.build.lock`. `mnv build` exits 1 before any routing row or `index/eng` folder exists. After the helper exits, `mnv build` exits 0, so the lock ends with its process.
- `src/mnv/build.py` has no test hook and no change.

## Task Commits

1. **Task 1: Tracer, reader keeps the old store** - `7b9e229` (test)
2. **Task 2: One build at a time** - `3105132` (test)

## Files Created/Modified

- `tests/test_build_concurrency.py` - the three COL-006 concurrency tests and their helper programs

## Decisions Made

See `key-decisions` in the frontmatter. No production code changed.

## Verification

- Tracer feedback gate (interactive, `end-of-phase`, automated verify): the Task 1 verify command passed again after its commit, so Task 2 went ahead.
- Mutation checks, reverted at once with `git checkout -- src/mnv/build.py`:
  - The build opens the live store read-write instead of the `.tmp` copy: Task 1 test fails.
  - The `flock` call in `build` is removed: both Task 2 tests fail.
- `uv run pytest tests/test_build.py tests/test_build_concurrency.py -q`: 8 passed, twice in a row (no leaked lock or connection).
- `uv run pytest`: 1953 passed, 5 deselected. `uv run ruff check .`: all checks passed.
- No helper process was left running after the suite (`pgrep` found none).
- `grep -c 'monkeypatch.setattr(os, "replace"' tests/test_build_concurrency.py` prints 1.

## TDD Gate Compliance

Task 2 has `tdd="true"`, but it adds tests for behaviour that plan 39-01 already built. The plan says `build.py` changes only if a test exposes a defect. So no RED commit exists: the tests passed on first run (unexpected green, by design). To show the tests can fail, the mutation checks above made them fail on a broken `build.py`. No GREEN commit exists because no production code changed.

## Deviations from Plan

None in code or scope. One process note: Task 2 (`tdd="true"`) has no failing-test commit, because it tests behaviour plan 39-01 already built; see "TDD Gate Compliance" above.

## Issues Encountered

None.

## Next Phase Readiness

- Plans 39-03 and 39-06 extend `build.py`. These tests guard the swap and the lock while they do.

## Self-Check: PASSED

- FOUND: tests/test_build_concurrency.py
- FOUND: 7b9e229
- FOUND: 3105132
