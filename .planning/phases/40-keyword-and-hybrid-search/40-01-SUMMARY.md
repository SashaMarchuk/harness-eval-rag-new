---
phase: 40-keyword-and-hybrid-search
plan: 01
subsystem: search
tags: [bm25, duckdb, rrf, hybrid-search, cli, cyrillic]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: terms and term_docs tables, windows table, mnv.terms.keyword_tokens
  - phase: 39-collections-routing-and-duplicates
    provides: meetings.duplicate_of and the guarded open_store_reader used by every query path
provides:
  - src/mnv/find.py with StoreRef, store_ref, Filters, Candidate, FindHit, fuse, ranked_ids, hits_for_store, merge_hits, bm25_scores, load_candidates, open_find_store, find
  - Query-time BM25 in DuckDB SQL with per-type N, avgdl and df (K1 1.5, B 0.75)
  - Reciprocal rank fusion of the top-50 BM25 and top-50 vector lists (RRF_K 60)
  - "`mnv find \"<query>\" --store DIR` with tab-separated SEM-004 result lines"
  - Module-level `_field` cleanup helper in cli.py, shared by `mnv semantic` and `mnv find`
affects: [40-03, 40-04, 40-05, mnv find filters, mnv show, MCP-008]

actuals:
  tokens: 6578
  tasks: 3
  commits: 3
plan_head_before: 50833c96d7f302b14e29cb71eceb4f4b1f41e3d6
plan_head_after: 2e8c2844e546d5c28ce7a26c1fb50ba770705755

tech-stack:
  added: []
  patterns:
    - "Constant SQL text with named `$param` bindings (dict) for BM25; per-type projections in a fixed `_FIND_PROJECTIONS` map"
    - "Stores are opened only through open_find_store (guarded, read-only) inside closing(...)"
    - "Discrimination of tests proven by named source mutations, each reverted before commit"

key-files:
  created:
    - src/mnv/find.py
    - tests/test_find.py
  modified:
    - src/mnv/cli.py

key-decisions:
  - "load_candidates returns item id -> (Candidate, embedding); find splits it into the candidate map and the vector score map"
  - "mnv.find is imported at the top of cli.py: mnv.semantic and numpy already load at CLI start, so this adds no startup cost"
  - "The window projection orders by window_id so candidate loading is deterministic; ranking still sorts by (-score, id)"

patterns-established:
  - "Filters is the one place later plans add speaker, date and duplicate predicates; the BM25 `allowed` CTE already joins meetings"
  - "find collects every store's hits before merge_hits, so cross-store merging (40-04) needs no change to find"

requirements-completed: [SEM-002, SEM-003, SEM-004]

coverage:
  - id: D1
    description: "mnv find \"п'ятницю\" and \"РЕЛІЗ\" return the release window first with the keyword flag set (ticket check 8)"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_find.py#test_cyrillic_keywords_find_release_window"
        status: pass
    human_judgment: false
  - id: D2
    description: "Accented and case variants of a name (йосип, ЙОСИП, Йосип) find the same window (ticket check 9)"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_find.py#test_accents_fold_the_same_way"
        status: pass
    human_judgment: false
  - id: D3
    description: "Keyword search runs on a guarded read-only connection with the network blocked and loads no extension (ticket check 10)"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_find.py#test_keyword_search_offline_and_locked"
        status: pass
    human_judgment: false
  - id: D4
    description: "Query-time BM25 equals a Python reference with per-type statistics; a token-free query ranks by vector alone; repeated runs print the same output"
    requirement: SEM-002
    verification:
      - kind: unit
        ref: "tests/test_find.py#test_bm25_matches_reference_formula"
        status: pass
      - kind: integration
        ref: "tests/test_find.py#test_query_without_keyword_tokens_ranks_by_vector"
        status: pass
      - kind: integration
        ref: "tests/test_find.py#test_repeated_find_is_identical"
        status: pass
    human_judgment: false
  - id: D5
    description: "RRF arithmetic (1/61 + 1/63 above 2/62), top-50 lists, empty lists and the D-04 merge order with kept vector score and keyword flag (ticket check 11)"
    requirement: SEM-003
    verification:
      - kind: unit
        ref: "tests/test_find.py#test_fusion_arithmetic"
        status: pass
      - kind: unit
        ref: "tests/test_find.py#test_lists_hold_top_50"
        status: pass
      - kind: unit
        ref: "tests/test_find.py#test_fusion_of_empty_lists"
        status: pass
      - kind: unit
        ref: "tests/test_find.py#test_merge_order_and_hit_fields"
        status: pass
    human_judgment: false
  - id: D6
    description: "mnv find --store DIR prints 9 tab-separated fields per hit; a missing store gives one mnv: error line with exit 1"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_find.py#test_cyrillic_keywords_find_release_window"
        status: pass
      - kind: integration
        ref: "tests/test_find.py#test_find_missing_store"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-14
status: complete
---

# Phase 40 Plan 01: Hybrid search core (`mnv find --store`) Summary

**`mnv find "<query>" --store DIR` ranks a store's windows by query-time BM25 in DuckDB SQL (per-type N, avgdl and df) and by the store embedder's dot product. It fuses the two top-50 lists by RRF with k = 60 and prints tab-separated SEM-004 lines. All of this runs on a guarded read-only connection.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-14T15:40:12Z
- **Completed:** 2026-12-14T15:47:49Z
- **Tasks:** 3
- **Files modified:** 3

## Accomplishments
- New module `src/mnv/find.py` defines every interface that plans 40-03, 40-04 and 40-05 extend: `StoreRef`, `Filters`, `Candidate`, `FindHit`, `fuse`, `ranked_ids`, `hits_for_store`, `merge_hits`, `bm25_scores`, `load_candidates`, `open_find_store` and `find`.
- BM25 runs at query time in one constant SQL query over `terms`, `term_docs` and `meetings`. It uses `K1` and `B` from `mnv.index`. Every value is a bound parameter, and the query uses no extension.
- The `mnv find` subcommand is added. `_field` is now a module-level helper, and the `mnv semantic` output is unchanged (25 of 25 tests in `tests/test_cli_semantic.py` pass).
- `tests/test_find.py` has 11 tests (12 test cases) that cover ticket checks 8, 9, 10 and 11.

## Task Commits

1. **Task 1: Tracer, `mnv find` end to end** - `f977e55` (feat)
2. **Task 2: Fusion arithmetic, top-50 lists, merge order** - `758b1ed` (test)
3. **Task 3: Keyword side (BM25 reference, folding, token-free query, offline and locked)** - `2e8c284` (test)

**Plan metadata:** in the docs commit that adds this SUMMARY.

## Tracer gate

The run is interactive, `human_verify_mode` is `end-of-phase`, and the Task 1 verify is automated only. I re-ran the Task 1 verify after its commit: 3 passed. The tracer was verified end to end, and I continued to Tasks 2 and 3 with no checkpoint.

## TDD and test discrimination

Tasks 2 and 3 are marked `tdd="true"`, but Task 1 (the tracer) already built every function they test. So their tests passed on the first run, and no real RED state existed. As the plan asks, I proved instead that each test can fail. I applied each named mutation to `src/mnv/find.py`, ran the target test, and saw it fail. Then I reverted the file and checked it with `git diff --quiet` before each commit:

| Mutation | Target test | Result |
|---|---|---|
| `RRF_K = 61` | test_fusion_arithmetic | 1 failed |
| `LIST_SIZE = 51` | test_lists_hold_top_50 | 1 failed |
| collection key dropped from the `merge_hits` sort | test_merge_order_and_hit_fields | 1 failed |
| rank counted from 0 in `fuse` (extra) | test_fusion_of_empty_lists | 1 failed |
| `B` bound as 0.5 in the BM25 SQL | test_bm25_matches_reference_formula | 1 failed (1.836 vs 1.998) |
| `fold` removed from the query path (`query.lower().split()`) | test_accents_fold_the_same_way | 1 failed (`keyword_matched` False) |
| `open_store_reader(..., guarded=False)` in `open_find_store` | test_keyword_search_offline_and_locked | 1 failed (`main` returned 1: DuckDB refused the mixed configuration) |

## Files Created/Modified
- `src/mnv/find.py`: query-time BM25, the vector list, RRF, the cross-store merge and the `find` entry point.
- `src/mnv/cli.py`: the `find` subparser, the blank-query usage error, `_find_line`, `_run_find`, the `find` dispatch and the module-level `_field`.
- `tests/test_find.py`: tests for SEM-002 and SEM-003, with a module-scoped hash store built from `tests/fixtures/ukrainian-meeting.txt`.

## Decisions Made
- `load_candidates` returns `item id -> (Candidate, embedding)`. `find` splits this into the candidate map and the vector score map that `hits_for_store` takes.
- `cli.py` imports `mnv.find` at the top. `mnv.semantic` and numpy already load when the CLI starts, so this costs nothing and gives `_find_line` a real `FindHit` type.
- The window projection is `ORDER BY window_id`, so candidates load in a fixed order. Ranking does not depend on this order.

## Deviations from Plan

None. The plan was executed as written.

## Issues Encountered
- In Tasks 2 and 3 the new tests passed on their first run, which is an unexpected GREEN (`tdd.md` Fail-Fast rule 1). The cause: Task 1 (the tracer) already built every function, as the plan requires. The tests are not wrong. The mutation table above shows that each test fails when the behaviour it pins breaks.

## TDD Gate Compliance

- RED commits: `758b1ed` and `2e8c284`, both `test(40-01)`. GREEN commit: `f977e55`, `feat(40-01)`. No REFACTOR commit was needed.
- Violation (Fail-Fast rule 3): the `feat(40-01)` commit comes before both `test(40-01)` commits, so no RED commit precedes GREEN. The plan orders it this way: the tracer task builds the slice end to end before the `tdd="true"` tasks add their tests. The plan's frontmatter is `type: execute`, not `type: tdd`.
- Instead of a failing test run, the named source mutations in "TDD and test discrimination" show that each test discriminates. No machine RED evidence record was written, because no real RED state existed.

## Deferred Items
- A store format check. A format-1 store has no `terms` table, so `mnv find` on it gives a raw DuckDB catalog error. `main` still turns this into one `mnv: error:` line with exit 1. 40-RESEARCH Pitfall 6 and Assumption A13 call this check optional, and this plan does not ask for it.

## User Setup Required

None. No external service needs configuration.

## Next Phase Readiness
- Plans 40-03 and 40-04 can add filters to `Filters`, more projections to `_FIND_PROJECTIONS`, and predicates to the BM25 `allowed` CTE. They can also make `--store` one half of the D-05 group. `find` already merges hits across several stores.
- `uv run pytest`: 2017 passed, 5 deselected. `uv run ruff check .` passes. `pyproject.toml`, `uv.lock`, `openspec/` and `src/mnv/semantic.py` are unchanged.

## Self-Check: PASSED
- FOUND: src/mnv/find.py, src/mnv/cli.py, tests/test_find.py
- FOUND commits: f977e55, 758b1ed, 2e8c284
- Plan verification: `uv run pytest tests/test_find.py tests/test_cli_semantic.py tests/test_terms.py -q` gave 52 passed. `uv run pytest` gave 2017 passed. `uv run ruff check .` passed.

---
*Phase: 40-keyword-and-hybrid-search*
*Completed: 2026-12-14*
