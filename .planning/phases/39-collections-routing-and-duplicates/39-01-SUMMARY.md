---
phase: 39-collections-routing-and-duplicates
plan: 01
subsystem: database
tags: [duckdb, sqlite, routing, collections, fcntl, atomic-swap, config]

requires:
  - phase: 38
    provides: "format 2 layer store, manifest of synced files, folder and Drive sync"
provides:
  - "mnv build [--collection NAME]: routes every manifest file and writes index/<collection>/layers.duckdb"
  - "copy, modify and os.replace store writes under a non-blocking flock on index/.build.lock (design D2)"
  - "manifest schema version 2: files.source_path, routing, person_decisions, duplicate_pairs, classify_scores"
  - "mnv.routing: ManifestFile, Decision, RoutingRun, route_manifest, save_decisions, decision_line"
  - "mnv.store helpers: check_store_identity, create_store_schema, load_embedder, delete_meeting, insert_meeting"
  - "config: index_dir, collections, routing.rules (CollectionConfig, RoutingRule, RoutingConfig)"
affects: [39-02, 39-03, 39-04, 39-05, 39-06, 39-07, 39-08, phase-40]

actuals:
  tokens: 14642
  tasks: 2
  commits: 4
plan_head_before: 207cc4306880d61dc2fb89d9db0019c43fa8e1e7
plan_head_after: 979a7ca7b42d1c20b8676eefcdf7d3c1e9fdf25f

tech-stack:
  added: []
  patterns:
    - "Copy, modify, swap: live stores are opened read-only only; writes go to layers.duckdb.tmp and are published with os.replace"
    - "One build lock: fcntl.flock(LOCK_EX | LOCK_NB) on a lock file that is never deleted"
    - "Parse each manifest row once per build and reuse the Transcript for routing and insert"

key-files:
  created:
    - src/mnv/routing.py
    - src/mnv/build.py
    - tests/test_build.py
    - tests/test_collections_config.py
  modified:
    - src/mnv/config.py
    - src/mnv/manifest.py
    - src/mnv/store.py
    - src/mnv/cli.py
    - tests/test_manifest.py

key-decisions:
  - "A collection with no members and nothing to remove prints `<name>: no meetings` and writes nothing, also when an empty store already exists"
  - "select_embedder ProviderError is mapped to StoreError with ValueError, so a bad openai selection is one error line"
  - "COL-001 and COL-006 are advanced, not ticked: later plans of phase 39 own their remaining scenarios"

patterns-established:
  - "Build output: per collection in name order, one line per meeting sorted by id (removed, unchanged or the STO-001 insert line), then saved:, then held: <n>"
  - "Rule errors name routing.rules[N] (1-based) and never quote the value or the pattern"

# COL-001 and COL-006 are advanced, not complete: later phase 39 plans own open scenarios.
requirements-completed: []

coverage:
  - id: D1
    description: "mnv sync then mnv build writes index/eng and index/finance, each holding only its own meetings in every table"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build.py#test_build_two_collections_each_hold_only_their_own_meetings"
        status: pass
    human_judgment: false
  - id: D2
    description: "A second build with nothing changed prints unchanged lines and leaves both store files byte and mtime identical"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_build.py#test_second_build_reports_unchanged_and_rewrites_nothing"
        status: pass
    human_judgment: false
  - id: D3
    description: "After a rule change, meetings move to the new store and leave no row (terms included) in the old one"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_build.py#test_changed_rule_moves_meeting_on_next_build"
        status: pass
    human_judgment: false
  - id: D4
    description: "A file no rule matches is held with `no rule matched` and stored nowhere"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_build.py#test_unmatched_file_is_held_and_not_stored"
        status: pass
    human_judgment: false
  - id: D5
    description: "A person decision wins over every rule (collection or exclude)"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_build.py#test_person_decision_wins_over_the_rules"
        status: pass
    human_judgment: false
  - id: D6
    description: "Version 1 manifest migrates to version 2; an up-to-date manifest is not changed"
    verification:
      - kind: unit
        ref: "tests/test_manifest.py#test_version_1_manifest_migrates_to_version_2"
        status: pass
    human_judgment: false
  - id: D7
    description: "D-04 and D-05 configuration errors, each one line naming the rule number"
    requirement: COL-001
    verification:
      - kind: unit
        ref: "tests/test_collections_config.py"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 01: Collections build tracer Summary

**`mnv build` routes every manifest file (person decision, then first matching folder/source/name rule), stores the decisions in manifest schema v2, and writes one DuckDB store per collection by copy, modify and `os.replace` under a non-blocking `fcntl.flock` build lock.**

## Performance

- **Duration:** about 15 min
- **Started:** 2026-12-14T10:43:59Z
- **Completed:** 2026-12-14
- **Tasks:** 2
- **Files modified:** 9 (4 created, 5 modified)

## Accomplishments

- New `mnv build [--collection NAME]` command. It checks every existing store's identity read-only before it changes anything (STO-002). It then routes the manifest, saves the decisions, and rewrites only the collections that changed (D-16).
- Store writes follow design D2. The build deletes a stale `layers.duckdb.tmp` and its `.wal`, copies the store, commits and runs `CHECKPOINT`, then calls `os.replace`. On failure it removes both temp files. The lock is `index/.build.lock`; a second build gets `a build is running`.
- The manifest is now schema version 2, with a migration that runs at most once. Opening an up-to-date manifest writes nothing.
- The store helpers were extracted from `_write_store`. `mnv ingest` output and messages are unchanged: `tests/test_store.py` and `tests/test_cli_ingest.py` pass without edits.
- New config keys `index_dir`, `collections` and `routing.rules` with the D-04 and D-05 errors. No README table row was added; `tests/test_config_docs.py` passes.

## Task Commits

1. **Task 1: Tracer, `mnv sync` then `mnv build` writes `index/eng` and `index/finance`**: `ffb4397` (feat)
2. **Task 2: Collection and rule configuration errors**: `87f5f06` (test)
3. **Test hardening after review**: `979a7ca` (test). Name cases no longer share the credential environment; path-like names and `--collection ../x` are covered (T-39-01); the moved-meeting terms check first proves the terms rows exist.

The measured `commits: 4` also counts the first docs commit `e0ccbd3`.

## Files Created/Modified

- `src/mnv/routing.py`: routes manifest rows (person decision, then rules, else hold), saves decisions, formats decision lines.
- `src/mnv/build.py`: embedder choice, build lock, per-collection plan, copy/modify/swap write.
- `src/mnv/config.py`: `INDEX_DIR_DEFAULT`, `COLLECTION_NAME`, `RULE_CONDITIONS`, `RULE_ACTIONS`, the three dataclasses, the readers and builders.
- `src/mnv/manifest.py`: `SCHEMA_VERSION = 2`, `files.source_path`, four new tables, `_migrate`.
- `src/mnv/store.py`: `check_store_identity`, `create_store_schema`, `load_embedder`, `delete_meeting`, `insert_meeting`.
- `src/mnv/cli.py`: `build` subcommand, `_run_build`, `BuildError` in the `main` except tuple.
- `tests/test_build.py`: five build tests. `tests/test_collections_config.py`: 31 configuration cases. `tests/test_manifest.py`: migration test and version 2 assertion.

## Decisions Made

- `<name>: no meetings` is printed whenever a collection has no members and nothing to remove. The plan names only the case with no store. An empty existing store now gets the same line instead of no output at all.
- `select_embedder` can raise `ProviderError` (openai selected without an openai role). The build maps it to `StoreError` together with `ValueError`, so `main` prints one error line instead of a traceback (Pitfall 6).
- An openai embedder loaded once serves several stores. Its dimension is checked against each existing store's stored width, not only the first.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing test] Person decision order had no test**
- **Found during:** Task 1
- **Issue:** Must-have truth 2 says "person decision first", but no listed test covered it, and AGENTS.md requires a test for every change.
- **Fix:** Added `test_person_decision_wins_over_the_rules`. A person decision moves an eng meeting to finance and excludes another; `eng: no meetings` is printed and no eng store is created.
- **Files modified:** `tests/test_build.py`
- **Commit:** `ffb4397`

**2. [Rule 2 - Missing coverage] Extra shape cases in Task 2**
- **Found during:** Task 2
- **Issue:** `routing.rules[N] must be a mapping` and `index_dir has an invalid value` were Task 1 messages with no test.
- **Fix:** Added both to `test_collection_and_routing_shape_errors`.
- **Files modified:** `tests/test_collections_config.py`
- **Commit:** `87f5f06`

### Workflow deviation

- **Requirements not ticked:** COL-001 (routing rules) and COL-006 (collection stores) stay unchecked in `.planning/REQUIREMENTS.md`. Plans 39-02, 39-03, 39-04, 39-05, 39-07 and 39-08 also list them. Open scenarios include: COL-006 "Readers are never blocked" and "One build at a time" (39-08), and the `mnv route --dry-run` half of COL-001 "When routing runs" (39-04).

## TDD Gate Compliance

Task 2 (`tdd="true"`) had no failing RED run. Task 1 had already built the configuration rules, and the plan says to fix `config.py` "only where a test shows a gap". On their first run the new tests were an unexpected green, so I checked why: the feature existed. Mutation check: I temporarily allowed `_` and 64-character names, dropped `re.IGNORECASE`, accepted `exclude: false` and `hold: "yes"`, and changed the no-condition message. Six tests failed; I restored the committed `config.py`, and all 27 passed again. No `feat` commit follows the `test` commit because no production change was needed.

## Issues Encountered

- `tests/test_command_provider.py` failed once in each of two runs (psutil errors on darwin), in tests this plan does not touch. Logged in `deferred-items.md`. The final full suite passed: 1870 passed, 5 deselected.

## Known Stubs

None. Unreadable files: a stored meeting whose cache file cannot be read is not a member, so the build removes it. Plan 39-03 keeps such rows (stated in this plan, step 5f).

## Threat Flags

None beyond the plan's threat model. T-39-01 (collection name as a path part): `COLLECTION_NAME.fullmatch` runs at load (tests refuse `..`, `a/b`, `a.b`), and `--collection` must name a configured collection (`test_unknown_collection_option_is_one_error_line`). T-39-02: only decisions with action `collection` are inserted. T-39-03 and T-39-05: covered by the lock and the temp-file cleanup. T-39-06: errors name key paths only. T-39-SC: no package installed.

## Next Phase Readiness

- Plan 39-08 can test the lock and the reader behaviour against real processes, using `mnv.build.LOCK_FILE` and `build()`.
- Plans 39-02 to 39-06 can extend `RULE_CONDITIONS`, `ManifestFile`, `_decide` and `_build_locked` through the names fixed in `<interfaces>`.

## Self-Check: PASSED

- Files found: src/mnv/routing.py, src/mnv/build.py, tests/test_build.py, tests/test_collections_config.py
- Commits found in HEAD history: ffb4397, 87f5f06, 979a7ca
