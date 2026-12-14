---
phase: 40-keyword-and-hybrid-search
plan: 04
subsystem: search
tags: [mnv-find, collections, duplicates, argparse, duckdb, openai, cli]

requires:
  - phase: 40-keyword-and-hybrid-search
    provides: "plans 40-01 and 40-03: mnv.find (StoreRef, store_ref, Filters, load_candidates, bm25_scores, open_find_store, find), the find subparser and _run_find"
  - phase: 39-collections-routing-and-duplicates
    provides: "Config.collections, Config.index_dir, one store per collection at <index_dir>/<name>/layers.duckdb, meetings.duplicate_of set by mnv build"
provides:
  - "`mnv.find.resolve_stores(config, *, store, collections, index_dir)`: one store, chosen collections, or every configured collection in name order"
  - "`mnv find --collection NAME` (repeatable) and `--store DIR` as one optional exclusive group (D-05); `--index-dir DIR`"
  - "One `mnv: error:` line with a hint for an unknown collection, a store not built, no configured collection, and a store of another format"
  - "`mnv find --include-duplicates`; linked duplicates are hidden before ranking by default (D-18)"
  - "`two_collections` fixture in tests/conftest.py (eng and finance stores built by mnv sync and mnv build)"
affects: [40-05, mnv show, MCP-008]

actuals:
  tokens: 5905
  tasks: 3
  commits: 5
plan_head_before: f235b1860e61dbe855b21bf8237c7fb0819f2125
plan_head_after: 0736f314dabed1852d5d80bb68fa7635b9faa2e8

tech-stack:
  added: []
  patterns:
    - "Meeting filters (date bounds and the duplicate predicate) live in one `_MEETING_PREDICATES` SQL fragment, used by every find projection and the BM25 `allowed` CTE; `_meeting_parameters(filters)` binds exactly its three names"
    - "Store selection is resolved by one function (`resolve_stores`) before any store opens, so a bad name never becomes a path"

key-files:
  created: []
  modified:
    - src/mnv/find.py
    - src/mnv/cli.py
    - tests/conftest.py
    - tests/test_cli_find.py

key-decisions:
  - "resolve_stores raises ConfigError for an unknown collection and for no configured collection; main already turns ConfigError into one mnv: error: line with exit 1"
  - "The missing-store message of open_find_store stays as it was (it names the path and mnv build), so a collection store that is not built needs no new wording"
  - "open_find_store checks store_info.format_version after opening and closes the connection before it raises; a store without a readable format row reports format unknown"
  - "The duplicate predicate is a bound $include_duplicates parameter; N, avgdl and df stay whole-store per type, as for the date filter"

patterns-established:
  - "Mutation checks run only on committed code and are reverted with git checkout -- <file>, then confirmed with git diff --quiet"

requirements-completed: [SEM-003, SEM-004]

coverage:
  - id: D1
    description: "mnv find --collection finance reads only the finance store; with no store option every configured collection is read (ticket check 13)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_one_collection"
        status: pass
    human_judgment: false
  - id: D2
    description: "Hits of several stores merge by fused score descending, then collection, then id; the finance window prints first although eng is opened first (D-04, D-17)"
    requirement: SEM-003
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_default_reads_every_collection_in_order"
        status: pass
    human_judgment: false
  - id: D3
    description: "--index-dir replaces the configured index_dir; --store with --collection is a usage error with exit 2 (D-05)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_index_dir_option"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_store_and_collection_are_exclusive"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unknown collection, store not built, no configuration and a format-1 store each give one mnv: error: line with a hint, exit 1 and empty stdout"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_collection_errors"
        status: pass
    human_judgment: false
  - id: D5
    description: "Linked duplicate meetings are hidden before ranking and returned with --include-duplicates (ticket check 15, D-18)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_duplicates_hidden"
        status: pass
    human_judgment: false
  - id: D6
    description: "An openai store built for remote:small, queried with remote:large configured, gives one error line naming both models and makes no provider request (ticket check 18, STO-002 query scenario)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_openai_model_mismatch"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-12-14
status: complete
---

# Phase 40 Plan 04: `mnv find` collections, store errors and duplicates Summary

**`mnv find` now reads one store (`--store DIR`), chosen collections (`--collection NAME`, repeatable) or every configured collection in `--index-dir`. Results merge across stores by fused score. Every store problem is one `mnv: error:` line with a hint before any output. Linked duplicate meetings are hidden unless `--include-duplicates` is given.**

## Performance

- **Duration:** about 8 min
- **Started:** 2026-12-14T16:13:12Z
- **Completed:** 2026-12-14T16:21:24Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments
- `resolve_stores` in `src/mnv/find.py` picks the stores. With `--store`, it returns one store labelled by its folder name (D-12). With `--collection`, it checks each name against `config.collections` before it builds any path (T-40-11). With neither, it returns every configured collection in name order at `<index_dir>/<name>` (D-17).
- On `mnv find`, `--store` and `--collection` form one optional, mutually exclusive group (D-05). `--index-dir` replaces the configured `index_dir`.
- `open_find_store` refuses a store whose `format_version` is not `2`. The line is `unsupported layer store format <found>: rebuild <path> with mnv build or mnv ingest` (Assumption A13).
- `_MEETING_PREDICATES` holds the date bounds and the new duplicate predicate. Every find projection and the BM25 `allowed` CTE use it, so duplicates drop out before ranking (D-06, D-18).
- The openai model check on the query path is proven by a test. No code change was needed: `open_store_embedder` refuses before any provider object exists.
- New tests in `tests/test_cli_find.py` cover ticket checks 13, 15 and 18.

## Task Commits

1. **Task 1 (tracer): `--collection` and the default collections** - `6c5b7fc` (feat)
2. **Task 2: merge order, `--index-dir`, D-05 and store error lines** - `429f66b` (test, RED), `88880d6` (feat, GREEN)
3. **Task 3: duplicates and the openai model check** - `5dee650` (test, RED), `0736f31` (feat, GREEN)

**Plan metadata:** in the docs commit that adds this SUMMARY.

## Tracer gate

The run is not in auto mode. `human_verify_mode` is `end-of-phase`, and the Task 1 verify is automated only. After the commit I re-ran the Task 1 verify, and 1 test passed. As a mutation check, I made `resolve_stores` ignore `--collection`, and `test_one_collection` failed. Then I reverted it. I continued to Tasks 2 and 3 with no checkpoint.

## TDD and test discrimination

RED evidence: I ran pytest with `--junitxml` and passed each record to `gsd_run check tdd-red-evidence`. Both records got `RED_EVIDENCE_OK`. The records are git-ignored under `.gsd/tdd-evidence/40-04/`.
- Task 2 RED (`429f66b`): the target was `test_collection_errors[old-format]`. It failed on `assert (code, lines) == (1, [])`: the format-1 store was queried and printed results with exit 0. Semantic assessment: the right test failed for the right reason, which is that no format check existed. The other 6 cases passed at RED. They pin behaviour that Task 1 built, so they are guard tests, proven by the mutations below.
- Task 3 RED (`5dee650`): the target was `test_duplicates_hidden`. It failed on the "every id starts with `<primary>#`" assertion, because the duplicate meeting's utterances printed. Semantic assessment: the feature was absent, and there was no fixture or import fault. `test_openai_model_mismatch` passed at RED, as the plan expects (it is a guard test).

I applied each mutation below to the committed source and ran it against its target test. The test failed every time. Then I reverted the file with `git checkout -- <file>` and confirmed the revert with `git diff --quiet`:

| Mutation | Target test | Result |
|---|---|---|
| `resolve_stores` ignores `--collection` | test_one_collection | 1 failed |
| `merge_hits` concatenates per-store hits in store order, with no sort | test_default_reads_every_collection_in_order | 1 failed (eng lines print before the finance window) |
| `config.index_dir` used even when `--index-dir` is given | test_index_dir_option | 1 failed |
| exclusive group replaced by two plain options | test_store_and_collection_are_exclusive | 1 failed |
| format check removed | test_collection_errors[old-format] | 1 failed, 3 passed |
| collection name check removed | test_collection_errors[unknown-collection] | 1 failed, 3 passed (the line then names a missing path, not `unknown collection nope`) |
| "no collections configured" error removed | test_collection_errors[no-configuration] | 1 failed, 3 passed |
| duplicate predicate removed from `load_candidates` (always include) | test_duplicates_hidden | 1 failed |
| `--include-duplicates` not passed into `Filters` | test_duplicates_hidden | 1 failed |
| query embedded through `OpenAIEmbedder(role)` before `open_store_embedder` checks the store | test_openai_model_mismatch | 1 failed (`unexpected provider request`) |

## Files Created/Modified
- `src/mnv/find.py`: `resolve_stores`, the format check in `open_find_store`, `_MEETING_PREDICATES` (it replaces `_DATE_PREDICATES`) and `_meeting_parameters`. The BM25 SQL is now an f-string that embeds `_MEETING_PREDICATES`.
- `src/mnv/cli.py`: the D-05 group (`--store`, `--collection`), `--index-dir`, `--include-duplicates`, and `_run_find` calls `resolve_stores`.
- `tests/conftest.py`: the `two_collections` fixture and its configuration and meeting text, copied from `tests/test_build.py`.
- `tests/test_cli_find.py`: 7 new tests (10 cases), plus local duplicate helpers copied from `tests/test_duplicates.py`.

## Decisions Made
- `resolve_stores` raises `ConfigError` for an unknown collection and for no configured collection. `main` already turns it into one `mnv: error:` line with exit 1.
- The existing missing-store line (`layer store missing at <path>; run mnv ingest or mnv build first`) also serves a collection whose store is not built. It names the path and `mnv build`.
- `open_find_store` closes the connection before it raises the format error. A store with no readable `format_version` row reports format `unknown`.
- The duplicate predicate is a bound `$include_duplicates` parameter. N, avgdl and df stay whole-store per type, as for the date filter (40-03, Assumption A1).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Test discrimination] The D-05 test also asserts the argparse message**
- **Found during:** Task 2
- **Issue:** An unknown option also exits 2 with `usage: mnv find`. Exit code and stream alone cannot show that the exclusive group exists.
- **Fix:** The test also asserts `argument --collection: not allowed with argument --store`.
- **Files modified:** tests/test_cli_find.py
- **Committed in:** `429f66b`

---

**Total deviations:** 1 auto-fixed (Rule 2, test-only)
**Impact on plan:** The test is stricter. Production scope is unchanged.

## Issues Encountered
- During Task 1, before the first commit, I ran a mutation check and reverted it with `git checkout -- src/mnv/find.py`. That also discarded the uncommitted `resolve_stores` edit. I re-applied the edit before the commit, and from then on I ran mutations only on committed code. No committed work was affected.

## Deferred Items
- None new.

## User Setup Required

None. No external service needs configuration.

## Next Phase Readiness
- Plan 40-05 (`mnv show`) can reuse `resolve_stores` for D-13 and `open_find_store` for the format check.
- Follow-up ticket (out of scope for phase 40; goes to a new ticket): openai query-prefix check. STO-002 also names a prefix mismatch on an openai query, but the query path checks only the model and the dimension (40-RESEARCH Open Question 1, RESOLVED). Ticket 100 asks only for the model case, so this plan changes no code for it.
- `uv run pytest`: 2052 passed, 5 deselected. `uv run ruff check .` passes. `pyproject.toml`, `uv.lock`, `openspec/`, `src/mnv/semantic.py` and `src/mnv/store.py` are unchanged.

## Self-Check: PASSED
- FOUND: src/mnv/find.py, src/mnv/cli.py, tests/conftest.py, tests/test_cli_find.py
- FOUND commits: 6c5b7fc, 429f66b, 88880d6, 5dee650, 0736f31
- Plan verification: `uv run pytest tests/test_find.py tests/test_cli_find.py tests/test_build.py tests/test_duplicates.py -q` gave 67 passed. `uv run pytest` gave 2052 passed. `uv run ruff check .` passed.
- Task verifies: Task 1 gave 1 passed, Task 2 gave 7 passed (the `test_index_dir_option` and `test_collection_errors` pair gave 5 passed), Task 3 gave 2 passed.
- Acceptance greps: `def resolve_stores` 1, `def two_collections` 1, `unsupported layer store format` 1, `include-duplicates` in cli.py 1, `duplicate_of` in find.py 2.

---
*Phase: 40-keyword-and-hybrid-search*
*Completed: 2026-12-14*
