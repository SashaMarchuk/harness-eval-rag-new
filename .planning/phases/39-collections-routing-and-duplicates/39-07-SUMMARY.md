---
phase: 39-collections-routing-and-duplicates
plan: 07
subsystem: docs
tags: [readme, routing, collections, backup, acceptance, privacy]

requires:
  - phase: 39-01
    provides: "mnv build, collections and routing.rules config, routing and person_decisions tables"
  - phase: 39-02
    provides: "keywords condition, classify pre-score, fake_classify fixture"
  - phase: 39-04
    provides: "mnv route [--dry-run], mnv review [KEY --collection NAME | --exclude]"
provides:
  - "README `## Collections and routing` with `### Routing example` (eng and finance, the two COL-001 rules) and `### What to back up`"
  - "tests/test_readme_collections.py: the README example loads and runs through sync, route --dry-run and build"
  - "tests/test_collections_acceptance.py: COL-002 review display and COL-003 privacy gate with fake embed and summarize"
affects: [39-06, phase-40]

actuals:
  tokens: 3500
  tasks: 2
  commits: 2
plan_head_before: 9c1c4a6370a7f4808d31acca2a222a4c094c5637
plan_head_after: 8a9d5f5253f06554eeb659ddbcfa89d9aea4cf05

tech-stack:
  added: []
  patterns:
    - "README example blocks are extracted by `### <title>` and run in the tests, so the docs cannot drift from the code"
    - "Privacy test pairs every negative check with a positive control that proves the fake provider is wired in"

key-files:
  created:
    - tests/test_readme_collections.py
    - tests/test_collections_acceptance.py
  modified:
    - README.md

key-decisions:
  - "The README gets its own `## Collections and routing` section with no table; the `## Configuration` table stays unchanged for phase 40"
  - "The README notes that a Google Drive file whose name contains `/` can match a `folder` rule (39-05 deferred item)"

patterns-established:
  - "Test configs that hold JSON in argv are written with yaml.safe_dump"

# Not ticked: the orchestrator marks requirements when the phase is verified.
requirements-completed: []

coverage:
  - id: D1
    description: "The README routing example loads, passes validate_complete and needs no environment variable"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_readme_collections.py#test_readme_routing_example_loads"
        status: pass
    human_judgment: false
  - id: D2
    description: "The README example routes by the first matching rule in mnv route --dry-run and builds index/eng and index/finance"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_readme_collections.py#test_readme_routing_example_first_matching_rule_wins"
        status: pass
    human_judgment: false
  - id: D3
    # No requirement ID: the backup guidance comes from D-19 and tasks.md group 2 (ticket check 7).
    description: "README What to back up names the config file, .mnv with manifest and mnv add cache, and a rebuildable index"
    verification:
      - kind: unit
        ref: "tests/test_readme_collections.py#test_readme_backup_section_names_the_folders"
        status: pass
    human_judgment: false
  - id: D4
    description: "mnv review and mnv route --dry-run show eng=0.85 finance=0.75 for a meeting held by the pre-score"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_collections_acceptance.py#test_review_shows_both_unsure_scores"
        status: pass
    human_judgment: false
  - id: D5
    description: "No held or excluded text reaches the fake embed server or summarize command; routed text does; a person exclusion embeds nothing"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_collections_acceptance.py#test_held_and_excluded_text_never_reaches_embed_or_summarize"
        status: pass
    human_judgment: false

duration: 4min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 07: Collections README and acceptance tests Summary

**The README now has a two-collection routing example and backup guidance, and the tests run that example as written. Two acceptance tests prove that `mnv review` shows unsure scores and that held or excluded text never reaches a model.**

## Performance

- **Duration:** about 4 min
- **Started:** 2026-12-14T12:07:18Z
- **Completed:** 2026-12-14T12:11:13Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- README `## Collections and routing` sits after `## Configuration` and before `## OpenAI-compatible provider examples`. It explains the routing order: person decision, first matching rule, then the optional `classify` pre-score.
- `### Routing example` has one YAML block with collections `eng` and `finance` and the two COL-001 rules. A `sh` block lists `mnv sync`, `mnv route --dry-run`, `mnv build`, `mnv review` and `mnv review <meeting-id> --collection finance`, and each command gets one sentence. One sentence covers upgrades: run `mnv sync` once so Drive files get their folder path.
- `### What to back up` names the configuration file and `<data_dir>` (`.mnv`), with the manifest and the `mnv add` cache. It says `<index_dir>` can be rebuilt with `mnv build`.
- The `## Configuration` table is unchanged, and `tests/test_config_docs.py` passes.
- COL-002 test (unsure score): with 0.85 for eng and 0.75 for finance, `mnv review` prints `classify not confident` and `eng=0.85 finance=0.75`. `mnv route --dry-run` shows `held` with the same scores.
- COL-003 test (privacy gate): a fake OpenAI embed server and a fake `summarize` command record every text they get. Neither gets `HELDMARKER` or `EXCLUDEDMARKER` during sync, route and build. `ROUTEDMARKER` does reach the embed fake. After `mnv review <a> --exclude` and a new build, no store holds the meeting and no new embed input has its text.

## Task Commits

1. **Task 1 (tracer): README example and backup section**: `2cd3eb3` (docs)
2. **Task 2: COL-002 and COL-003 acceptance tests**: `8a9d5f5` (test)

## Tracer Gate

After the Task 1 commit, its check (`uv run pytest tests/test_readme_collections.py tests/test_config_docs.py -q`) ran again and passed (12 tests). Task 2 then went ahead.

## TDD Gate Compliance

Task 2 adds only tests over code from plans 39-02 and 39-04, so there was no production step and no RED commit. The tests passed on the first run, as expected. Two mutations in a throwaway copy showed that the tests can fail:

- A rule that routes `other/` to `eng` makes the test fail with `AssertionError: HELDMARKER`.
- Without the patched `httpx.Client`, the build fails on the blocked network. This proves the build really calls the embed provider.
- Without `monkeypatch.delenv("MNV_EMBEDDER")`, the `hash` embedder runs and the test fails with `the fake embed server is not wired in`. This proves the positive control works.

The copy was deleted, and one `test(39-07)` commit holds the tests.

## Verification

- `uv run pytest`: 1979 passed, 5 deselected (the `model` tests).
- `uv run ruff check .`: all checks passed.
- `tests/test_no_local_paths.py` passes.

## Files Created/Modified

- `README.md`: new section `## Collections and routing` with `### Routing example` and `### What to back up`
- `tests/test_readme_collections.py`: `test_readme_routing_example_loads`, `test_readme_routing_example_first_matching_rule_wins`, `test_readme_backup_section_names_the_folders`
- `tests/test_collections_acceptance.py`: `test_review_shows_both_unsure_scores`, `test_held_and_excluded_text_never_reaches_embed_or_summarize`

## Deviations from Plan

None. The plan ran as written. The README also has one sentence from the 39-05 deferred items: a Google Drive file whose name contains `/` can match a `folder` rule. It sits next to the "`folder` is a literal prefix" line, as the orchestrator allowed.

The privacy test also checks the stores. The held and excluded meetings are in no store, and `eng` holds only the routed meeting. This is stronger than the plan asks, but it uses the same scenario.

## Issues Encountered

None.

## Known Stubs

None.

## Next Phase Readiness

- Plan 39-06 (duplicates) runs next. This plan touched no production code.
- Phase 40 adds the `index_dir`, `collections`, `routing.*` and `duplicates.*` rows to the configuration table.

## Self-Check: PASSED

- Files found: `README.md`, `tests/test_readme_collections.py`, `tests/test_collections_acceptance.py`, this SUMMARY.
- Commits found: `2cd3eb3`, `8a9d5f5`.
