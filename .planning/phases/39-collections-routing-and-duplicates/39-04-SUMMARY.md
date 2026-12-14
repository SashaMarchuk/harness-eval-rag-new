---
phase: 39-collections-routing-and-duplicates
plan: 04
subsystem: cli
tags: [routing, collections, review, person-decision, sqlite, dry-run]

requires:
  - phase: 39-01
    provides: "mnv.routing (route_manifest, save_decisions, decision_line, Decision), manifest tables routing and person_decisions, mnv build"
provides:
  - "mnv route: routes every manifest file, stores the decisions, prints one line per file; builds no store"
  - "mnv route --dry-run: prints the same lines and writes nothing; creates no manifest on a fresh project"
  - "mnv review: lists held files (meeting id, source, name, date or `no date`, reason, scores or `-`), or `nothing to review`"
  - "mnv review KEY --collection NAME | --exclude: records a person decision that wins over rules and scores on every later build"
  - "mnv.review: ReviewError, review_lines, check_collection, record_decision"
affects: [39-06, 39-07, 39-08]

actuals:
  tokens: 6538
  tasks: 2
  commits: 3
plan_head_before: e2ceea4da50f16723ba36947e9a2cdaedcc6ad6f
plan_head_after: eabc4fd9f7ab0a054afe890706c0f83844fff398

tech-stack:
  added: []
  patterns:
    - "A read-only command checks the manifest file exists before open_manifest, because opening creates it"
    - "Command-line names are checked against the config before any manifest is opened"
    - "Person decision and routing row are written in one BEGIN IMMEDIATE transaction"

key-files:
  created:
    - src/mnv/review.py
    - tests/test_cli_route_review.py
  modified:
    - src/mnv/cli.py

key-decisions:
  - "`mnv review KEY ...` without a manifest gives `unknown meeting id KEY` (exit 1) and creates no `.mnv` folder"
  - "`check_collection` is a public helper in mnv.review, used by the CLI before the manifest opens and again by record_decision"
  - "The dry-run test pins `mnv.routing.now_utc` to a distinct value, because `routed_at` has one-second precision and a wrong save could otherwise go unseen"

patterns-established:
  - "Route and review output fields are cleaned like `format_line` (control characters, U+2028, U+2029)"

requirements-completed: [COL-001, COL-003, COL-006]

coverage:
  - id: D1
    description: "mnv route prints and stores one decision per file and builds no store"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_route_prints_and_stores_each_decision"
        status: pass
    human_judgment: false
  - id: D2
    description: "mnv route --dry-run changes no manifest row, user_version, store byte or folder listing"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_route_dry_run_changes_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_route_without_a_manifest_creates_nothing"
        status: pass
      - kind: manual_procedural
        ref: "shasum -a 256 of .mnv/manifest.sqlite and index/*/layers.duckdb before and after mnv route --dry-run"
        status: pass
    human_judgment: false
  - id: D3
    description: "After a rule change the dry run shows the new decisions; the next build applies them"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_dry_run_after_rule_change_shows_new_decisions"
        status: pass
    human_judgment: false
  - id: D4
    description: "mnv review lists held files with the meeting id first, cleaned fields and scores"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_review_lists_held_files_with_id_first"
        status: pass
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_review_lines_clean_fields_and_format_scores"
        status: pass
    human_judgment: false
  - id: D5
    description: "A person decision wins after a file change, sync, build and a new rule"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_person_decision_survives_change_sync_and_build"
        status: pass
    human_judgment: false
  - id: D6
    description: "A person move leaves no row of the meeting in the old store, terms included"
    requirement: COL-006
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_person_move_leaves_no_rows_in_old_store"
        status: pass
    human_judgment: false
  - id: D7
    description: "Exclude, one-line errors, usage errors and a person decision naming a dropped collection"
    requirement: COL-003
    verification:
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_person_exclude_removes_meeting_and_route_shows_it"
        status: pass
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_review_errors_are_one_line"
        status: pass
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_review_usage_errors"
        status: pass
      - kind: integration
        ref: "tests/test_cli_route_review.py#test_person_decision_for_a_removed_collection_holds"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 04: Route and review commands Summary

**`mnv route [--dry-run]` shows and stores where every file goes. `mnv review` lists held files and records person decisions that win on every later build, including moves and exclusions.**

## Performance

- **Duration:** about 7 min
- **Started:** 2026-12-14T11:21:59Z
- **Completed:** 2026-12-14T11:28:26Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- `mnv route` runs `route_manifest`, then `save_decisions`. It prints `decision_line` for each file, sorted by meeting id, and builds no store.
- `mnv route --dry-run` skips `save_decisions`. Without a manifest it prints nothing and creates no folder.
- `mnv review` lists held files as six tab-separated fields. With nothing held it prints `nothing to review`.
- `mnv review KEY --collection NAME | --exclude` writes `person_decisions` and the `routing` row in one transaction. The file leaves the held list at once. The stores change on the next `mnv build`.
- Errors print one line and exit 1: unknown meeting id, unknown collection, removed meeting. Wrong option combinations exit 2.

## Task Commits

1. **Task 1 (tracer): `mnv route` and `mnv route --dry-run`**: `31f4745` (feat)
2. **Task 2: `mnv review` (TDD)**
   - RED: `0092275` (test), with 8 failing tests because `review` was not a command yet
   - GREEN: `eabc4fd` (feat), all 12 tests pass

## Manual Check (ticket check 8)

This ran in a temporary project with three files (eng, finance, other) and the `hash` embedder. It ran `mnv sync`, then `mnv build`, then `shasum -a 256` before and after `mnv route --dry-run`:

```
c6f6aec9501fd045e9d479c3eb2f44c8a98af37c0a2a330211b7931457c10655  .mnv/manifest.sqlite
3dec31cd6821b96fcc84f3d0f8b59a4206be6fa9a34c80c039c0a1002250634e  index/eng/layers.duckdb
3bbbec5c1a21e809ff6e39346c041e01632b2403b9d78cbd0b6accf268f10b44  index/finance/layers.duckdb
```

The hashes were identical after the dry run, and the dry run exited 0.

## Tracer Gate

Task 1's automated check (`uv run pytest tests/test_cli_route_review.py -q`) was run again after the commit and passed, so Task 2 went ahead. A mutation check showed that the dry-run tests fail when `--dry-run` saves.

## TDD Gate Compliance

- RED `0092275`: the failing tests were committed alone. The failures came from the missing `review` command (argparse `invalid choice: 'review'`).
- GREEN `eabc4fd`: the implementation was added, and the 12 tests pass.
- REFACTOR: none needed.

## Files Created/Modified

- `src/mnv/review.py`: `ReviewError`, `review_lines`, `check_collection`, `record_decision`
- `src/mnv/cli.py`: `route` and `review` subcommands, `_run_route`, `_run_review`, and `ReviewError` in the `main` except tuple
- `tests/test_cli_route_review.py`: 12 tests for COL-001, COL-003, COL-006 and D-01 to D-03

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] Key given but no manifest yet**
- **Found during:** Task 2
- **Issue:** `mnv review KEY --exclude` on a fresh project would call `open_manifest`, which creates `.mnv/manifest.sqlite`, only to report an unknown id.
- **Fix:** `_run_review` raises `unknown meeting id KEY` when the manifest file does not exist. Nothing is created. `test_review_errors_are_one_line` covers it.
- **Commit:** `eabc4fd`

**2. [Rule 2 - Test strength] Pinned clock in the dry-run test**
- **Found during:** Task 1
- **Issue:** `routed_at` has one-second precision. A dry run that wrongly saved within the same second as the build would leave the rows equal.
- **Fix:** the test sets `mnv.routing.now_utc` to a fixed 2099 value before the dry run. A mutation check confirmed that the test then fails.
- **Commit:** `31f4745`

**3. Additions beyond the plan text (small, in scope)**
- `check_collection(config, name)` is a public helper in `mnv.review`. The CLI uses it before the manifest opens (T-39-18), and `record_decision` uses it too.
- `test_review_lines_clean_fields_and_format_scores` covers the threat mitigation T-39-19 (a name with U+2028 or U+2029 cannot split a line). It also covers the `name=score` format, using a scores row written directly.
- `test_review_usage_errors` also checks `review --collection eng` without a key, the case the plan lists as "an option without a key".

## Issues Encountered

None.

## Known Stubs

None. Plan 39-06 adds review-band pair lines to `review_lines`, as the plan says.

## Deferred Note

- `review_lines` joins `routing` to `files` without a status filter, as the plan specifies. A held file that a later `mnv sync` marks `removed` stays listed until the next `mnv route` or `mnv build`, which drops its routing row.

## Verification

- `uv run pytest tests/test_cli_route_review.py -q`: 12 passed
- `uv run pytest tests/test_cli_sync.py tests/test_cli_config.py tests/test_build.py -q`: 146 passed
- `uv run pytest`: 1950 passed, 5 deselected
- `uv run ruff check .`: all checks passed
- `grep -c "dry-run" src/mnv/cli.py`: 1. `grep -c "def record_decision" src/mnv/review.py`: 1.

## Next Phase Readiness

- Plan 39-06 can append pair lines after `review_lines(conn)` in `_run_review`.
- Plan 39-07 can test the `keywords` route lines and the score column through `mnv route` and `mnv review`.

## Self-Check: PASSED

- Files: `src/mnv/review.py`, `src/mnv/cli.py`, `tests/test_cli_route_review.py` and this SUMMARY exist.
- Commits `31f4745`, `0092275` and `eabc4fd` are ancestors of HEAD.
