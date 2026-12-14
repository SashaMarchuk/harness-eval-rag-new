---
phase: 40-keyword-and-hybrid-search
plan: 03
subsystem: search
tags: [mnv-find, filters, argparse, duckdb, speaker, date-filter, cli]

requires:
  - phase: 40-keyword-and-hybrid-search
    provides: "plan 40-01: mnv.find (Filters, _FIND_PROJECTIONS, bm25_scores, load_candidates, find), the find subparser, _find_line and _field"
provides:
  - "`mnv find --from DATE --to DATE`: inclusive ISO date bounds that drop undated meetings, in the candidate SQL and the BM25 `allowed` CTE"
  - "`mnv find --limit N` (1 to 50, default 10) through `_parse_find_limit`"
  - "`mnv find --type` (repeatable, FIND_TYPES, default window) with utterance, segment and meeting projections"
  - "The D-16 standard-error line `mnv: the store has no items of type <type>` for unbuilt types, exit 0"
  - "`mnv find --speaker NAME` (D-14) via `mnv.find.speaker_matches`, applied before the top-50 cut"
  - "tests/test_cli_find.py: 14 tests (24 cases) for SEM-004 filters, result lines, label, embedder, usage errors and redaction"
affects: [40-04, 40-05, mnv find --collection, mnv show, MCP-008]

actuals:
  tokens: 5582
  tasks: 3
  commits: 5
plan_head_before: 6aa10f2316b9b4c3a083a2719ace8aabd75c963e
plan_head_after: 58ce711dd31342bce1a91f6b0561c21e50a5f7dc

tech-stack:
  added: []
  patterns:
    - "Date predicates as named `$date_from` / `$date_to` bindings shared by every projection and the BM25 CTE; each statement binds only the names it uses (DuckDB rejects extra named parameters)"
    - "Python-side filters (speaker) run inside load_candidates, so both ranked lists only ever see kept items"
    - "Usage-error tests assert the specific argparse message, so an unknown option (also exit 2) cannot pass for a missing validator"

key-files:
  created:
    - tests/test_cli_find.py
  modified:
    - src/mnv/find.py
    - src/mnv/cli.py

key-decisions:
  - "The speaker filter runs in load_candidates, so the vector map, the candidate map and the BM25 map (already restricted to candidate ids) all exclude filtered-out items before ranked_ids cuts to 50"
  - "speaker_matches is a public helper in mnv.find, so plan 40-04 and mnv show can reuse the D-14 rule"
  - "With only unbuilt types requested, _run_find opens and closes each store (a missing store is still exit 1) and never calls find, so no embedder loads"
  - "The no-items line is printed with print(..., file=sys.stderr) without redaction: it holds only a type name limited by argparse choices (T-40-10 accept)"

patterns-established:
  - "A filter-order test needs more than 50 items of one type, where the kept items rank below place 50 in both lists without the filter (test_speaker_filter_before_top_50)"

requirements-completed: [SEM-004]

coverage:
  - id: D1
    description: "--from and --to are inclusive at both ends, drop undated meetings and apply before ranking; a same-day range keeps that day and a reversed range prints nothing (ticket check 14)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_date_filter_from"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_date_filter_to_includes_end_date"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_date_filter_same_day"
        status: pass
    human_judgment: false
  - id: D2
    description: "Each result line has the 9 SEM-004 fields with a 4-decimal score, `no date`, `--:--:--`, `Unknown` and the first 200 characters of the window text, never its header (ticket check 12)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_result_lines"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_untimed_window_line"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_type_result_fields"
        status: pass
    human_judgment: false
  - id: D3
    description: "The collection field is the resolved store folder name (D-12, ticket check 20); the store's embedder is used whatever MNV_EMBEDDER says (D-03)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_store_label_is_folder_name"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_store_embedder_used_whatever_environment"
        status: pass
    human_judgment: false
  - id: D4
    description: "Bad --limit, --from, --to, --type, a blank query and a blank --speaker are usage errors (exit 2, nothing on stdout, no store opened); --limit accepts 1 to 50 and defaults to 10 (ticket check 17)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_find_usage_errors"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_limit_bounds"
        status: pass
    human_judgment: false
  - id: D5
    description: "--type decision, commitment or quote prints one stderr line per type and exit 0; mixed with window it prints the window results (D-09, D-16, ticket check 16)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_types_not_built"
        status: pass
    human_judgment: false
  - id: D6
    description: "--speaker matches a whole name after fold and lower case, on any one speaker, before the top-50 cut (D-14, D-06, ticket check 19)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_speaker_filter"
        status: pass
      - kind: integration
        ref: "tests/test_cli_find.py#test_speaker_filter_before_top_50"
        status: pass
    human_judgment: false
  - id: D7
    description: "A declared credential in transcript text is not printed by mnv find (T-40-09)"
    requirement: SEM-004
    verification:
      - kind: integration
        ref: "tests/test_cli_find.py#test_find_output_redacts_credentials"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-14
status: complete
---

# Phase 40 Plan 03: `mnv find` filters and options on one store Summary

**`mnv find` now takes `--from`/`--to` (inclusive ISO dates that drop undated meetings), `--limit` (1 to 50), a repeatable `--type` and `--speaker` (D-14 fold-and-lower match). Every filter runs before either top-50 list is cut. Unbuilt types get one `mnv: the store has no items of type <type>` line on standard error and exit 0.**

## Performance

- **Duration:** about 7 min
- **Started:** 2026-12-14T16:02:09Z
- **Completed:** 2026-12-14T16:08:42Z
- **Tasks:** 3
- **Files modified:** 3

## Accomplishments
- Date bounds sit in every `_FIND_PROJECTIONS` query and in the BM25 `allowed` CTE as bound `$date_from` / `$date_to` parameters. A NULL date fails both, so undated meetings drop out only when a bound is given. N, avgdl and df stay whole-store, per type (Assumption A1).
- New `utterance`, `segment` and `meeting` projections. An utterance's speaker becomes a one-item list, so a NULL speaker shows as `Unknown`. A meeting shows `--:--:--`, its participants and its summary.
- `--type` uses `action="append"` with `choices=FIND_TYPES` and no list default. A type given twice counts once (`dict.fromkeys`).
- `tests/test_cli_find.py` covers ticket checks 12, 14, 16, 17, 19 and 20.

## Task Commits

1. **Task 1 (tracer): date filter before ranking** - `66ae1f0` (feat)
2. **Task 2: result lines, label, embedder, `--limit`, usage errors** - `0219ef2` (test, RED), `a66d766` (feat, GREEN)
3. **Task 3: `--type`, unbuilt types, `--speaker`, limit bounds** - `2ed4c13` (test, RED), `58ce711` (feat, GREEN)

**Plan metadata:** in the docs commit that adds this SUMMARY.

## Tracer gate

The run is interactive. `human_verify_mode` is `end-of-phase`, and the Task 1 verify is automated only. After the commit I re-ran the Task 1 verify: 3 passed. As a mutation check, I removed the date predicate from the window projection, and all 3 date tests failed. Then I reverted it. I continued to Tasks 2 and 3 with no checkpoint.

## TDD and test discrimination

RED evidence: I ran pytest with `--junitxml` and passed each record to `gsd-tools check tdd-red-evidence`. Both records got `RED_EVIDENCE_OK`. The records are git-ignored under `.gsd/tdd-evidence/40-03/`.
- Task 2 RED (`0219ef2`): target `test_find_usage_errors[limit-0]`. The cases `limit-0`, `limit-51` and `limit-abc` failed on the planned message assertion, because argparse printed `unrecognized arguments: --limit ...`. Semantic assessment: the right test failed for the right reason, which is that the flag did not exist. The other Task 2 tests passed at RED, because they pin behaviour that plan 40-01 or Task 1 already built. These are guard tests, proven by the mutations below.
- Task 3 RED (`2ed4c13`): target `test_find_usage_errors[type-words]`. It failed on the message assertion. The new type, speaker and limit tests failed with `SystemExit: 2` on the unknown `--type` and `--speaker` options. Semantic assessment: the feature was absent, and there was no fixture or import fault.

Each mutation below was applied to the committed source and run against its target test. The test failed every time. Then I reverted the file with `git checkout -- <file>` and confirmed the revert with `git diff --quiet`:

| Mutation | Target test | Result |
|---|---|---|
| no date predicate in the window projection | the 3 date-filter tests | 3 failed |
| `text[:160]` in `_find_line` | test_result_lines | 1 failed |
| `store_ref` uses `path.name` without `resolve()` | test_store_label_is_folder_name | 1 failed (`{''} == {'custom'}` on `--store .`) |
| query embedded with `get_embedder(role=role)` (`MNV_EMBEDDER`) | test_store_embedder_used_whatever_environment | 1 failed (model load) |
| `--limit` cap of 20 (range check only) | test_limit_bounds | 1 failed (`--limit 50` rejected). test_find_usage_errors stays green, because 0, 51 and abc are rejected under either cap |
| `sys.stdout.write` in place of `_print_output` | test_find_output_redacts_credentials | 1 failed |
| unbuilt-type line sent to standard output | test_types_not_built | 1 failed |
| `default=["window"]` on `--type` | test_types_not_built | 1 failed |
| `.lower()` dropped from the speaker key | test_speaker_filter | 1 failed |
| speaker filter on the hits after the top-50 cut | test_speaker_filter_before_top_50 | 1 failed (`0 == 3`); test_speaker_filter still passes |
| meeting time `0` in place of NULL | test_type_result_fields[meeting] | 1 failed |

## Files Created/Modified
- `src/mnv/find.py`: `_DATE_PREDICATES`; the utterance, segment and meeting projections; date bounds in the BM25 `allowed` CTE; `speaker_matches`; the speaker filter in `load_candidates`.
- `src/mnv/cli.py`: `_parse_date`, `_parse_find_limit`, the `--from`, `--to`, `--limit`, `--type` and `--speaker` flags, the blank-speaker usage error, and the type split and no-items line in `_run_find`.
- `tests/test_cli_find.py`: new. It has 14 tests (24 cases).

## Decisions Made
- The speaker filter runs in `load_candidates`, so the candidate, vector and BM25 maps all exclude filtered-out items before `ranked_ids` cuts to 50.
- `speaker_matches` is public in `mnv.find`, so plan 40-04 and `mnv show` can reuse the D-14 rule.
- With only unbuilt types, `_run_find` opens and closes each store but never calls `find`. A missing store still gives exit 1, and no embedder loads (Assumption A9).
- The no-items line skips redaction, because it holds only an argparse-limited type name (T-40-10 accept).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical test proof] Added `--store .` from inside the store folder to `test_store_label_is_folder_name`**
- **Found during:** Task 2
- **Issue:** pathlib normalises `custom/` and `./custom` to the name `custom`. So the plan's named mutation (`Path(args.store).name` without `resolve()`) could not turn the planned cases red.
- **Fix:** Added a case that runs `--store .` with the working folder set to the store folder. The expected label is still `custom`.
- **Files modified:** tests/test_cli_find.py
- **Verification:** with the mutation, the test fails on `{''} == {'custom'}`.
- **Committed in:** `0219ef2`

**2. [Rule 2 - Missing critical test proof] Added `test_speaker_filter_before_top_50`**
- **Found during:** Task 3
- **Issue:** The sample stores have at most 44 utterances and 5 windows, so no list is ever cut. The named mutation "speaker filter after the top-50 cut" could not turn `test_speaker_filter` red.
- **Fix:** Added a new test. It ingests 60 `Ada` utterances that match `budget` and 3 `Zed` utterances that do not. Without the filter, all 50 lines are Ada. With `--speaker zed`, exactly the 3 Zed lines print.
- **Files modified:** tests/test_cli_find.py
- **Verification:** with the mutation, the new test fails (`0 == 3`) and `test_speaker_filter` still passes.
- **Committed in:** `2ed4c13`

**3. [Rule 2 - Test discrimination] Usage-error cases assert the specific message**
- **Found during:** Task 2
- **Issue:** An unknown option also exits 2 with `usage:` on standard error. Exit code and stream alone cannot show that `--limit`, `--type` or `--speaker` is validated.
- **Fix:** Each parametrized case also asserts its argparse message (for example `argument --limit: must be a whole number from 1 to 50`).
- **Files modified:** tests/test_cli_find.py
- **Committed in:** `0219ef2`, `2ed4c13`

---

**Total deviations:** 3 auto-fixed (all Rule 2, all test-only)
**Impact on plan:** These changes make the planned mutations provable. Production scope is unchanged.

## Issues Encountered
- DuckDB rejects a dict of named parameters that holds names a statement does not use (`Parameter argument/count mismatch`). Each projection binds only `date_from` and `date_to`, and the BM25 query binds its own six names.
- Task 2 is marked `tdd="true"`, but most of its tests pin behaviour that already existed, so only the `--limit` cases were truly RED. The mutation table shows that the other tests discriminate.

## Deferred Items
- None new. Plan 40-01 already deferred the format-1 store check.

## User Setup Required

None. No external service needs configuration.

## Next Phase Readiness
- Plan 40-04 can add `--collection`, `--index-dir` and `--include-duplicates`. The duplicate predicate goes next to `_DATE_PREDICATES`, and `_run_find` already builds a store list.
- `uv run pytest`: 2042 passed, 5 deselected. `uv run ruff check .` passes. `pyproject.toml`, `uv.lock`, `openspec/` and `src/mnv/semantic.py` are unchanged.

## Self-Check: PASSED
- FOUND: tests/test_cli_find.py, src/mnv/find.py, src/mnv/cli.py
- FOUND commits: 66ae1f0, 0219ef2, a66d766, 2ed4c13, 58ce711
- Plan verification: `uv run pytest tests/test_find.py tests/test_cli_find.py tests/test_cli_semantic.py -q` gave 62 passed. `uv run pytest` gave 2042 passed. `uv run ruff check .` passed.
- Acceptance greps: `dest="date_from"` 1, `def _parse_find_limit` 1, `choices=FIND_TYPES` 1, `has no items of type` 1.

---
*Phase: 40-keyword-and-hybrid-search*
*Completed: 2026-12-14*
