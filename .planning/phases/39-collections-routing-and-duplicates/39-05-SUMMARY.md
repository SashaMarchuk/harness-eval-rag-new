---
phase: 39-collections-routing-and-duplicates
plan: 05
subsystem: routing
tags: [routing, gdrive, sqlite, manifest, folder-rules, uploads]

requires:
  - phase: 39-01
    provides: "files.source_path column, route_manifest path and Doc handling, mnv build"
  - phase: 39-02
    provides: "routing conditions and config used by the rules under test"
provides:
  - "record_entry(..., source_path=...): files.source_path written on every sync (new, changed and unchanged rows)"
  - "folder sync stores the relative path; Drive sync stores the Drive label; uploads keep NULL"
  - "tests pinning folder rules for Drive files, folder files, uploads and rows synced before this phase"
affects: [39-07, phase-40]

actuals:
  tokens: 4567
  tasks: 2
  commits: 5
plan_head_before: f1333b758b74a34c4747571fb018d88b9f4fad09
plan_head_after: 0f49432350766adadbf34eda447dfa92ffb9e5bc

tech-stack:
  added: []
  patterns:
    - "The unchanged-content UPDATE refreshes source_path, so the path follows a Drive move"
    - "Mutation check stands in for a RED run when a test pins behaviour that already exists"

key-files:
  created:
    - tests/test_routing_paths.py
  modified:
    - src/mnv/sources.py
    - tests/test_gdrive.py
    - .planning/phases/39-collections-routing-and-duplicates/deferred-items.md

key-decisions:
  - "routing.py stays unchanged: every new test passed against the plan 39-01 path and Doc handling, and mutations of _rule_path and _matches each fail a test"
  - "The upload test also runs with the upload's absolute parent folder as the folder prefix; the plan's eng/ case alone cannot fail when uploads are routed by their path (T-39-23)"
  - "A Doc whose title ends in .txt is not seen as a Doc export at build and takes a file-name date; logged as deferred because a fix needs the mime type in the manifest"

patterns-established:
  - "folder tests check both the routing row (decision, basis, rule, reason) and the store contents"

# COL-001 is advanced, not ticked: the orchestrator ticks it when phase 39 is verified.
requirements-completed: []

coverage:
  - id: D1
    description: "Sync stores the path inside the source on new, unchanged, moved and changed Drive rows"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_path_is_stored_on_every_sync"
        status: pass
    human_judgment: false
  - id: D2
    description: "A folder: Meetings/ rule routes a Drive file in the Meetings folder to eng; a root Drive file is held"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_folder_rule_routes_drive_subfolder_file"
        status: pass
    human_judgment: false
  - id: D3
    description: "A Doc titled Plan.docx builds as text with the Drive created date 2026-11-30"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_doc_export_builds_as_text_with_created_date"
        status: pass
    human_judgment: false
  - id: D4
    description: "A Drive row with no stored path is held until the next sync fills the path, then routes to eng"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_gdrive.py#test_drive_row_without_path_routes_after_next_sync"
        status: pass
    human_judgment: false
  - id: D5
    description: "An upload never matches a folder rule (relative or absolute prefix); a source: upload rule routes it"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_routing_paths.py#test_upload_has_no_folder_but_a_source_rule_matches"
        status: pass
    human_judgment: false
  - id: D6
    description: "folder eng/ is a literal prefix: eng/a.txt matches, engineering/b.txt and x/eng/c.txt are held"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_routing_paths.py#test_folder_condition_is_a_literal_prefix"
        status: pass
    human_judgment: false
  - id: D7
    description: "Folder-source rows with a NULL source_path still route by their source file id"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_routing_paths.py#test_folder_rows_without_a_stored_path_route_by_their_key"
        status: pass
    human_judgment: false

duration: 11min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 05: Source paths for folder rules Summary

**Every `mnv sync` now stores each file's path inside its source (`files.source_path`, D-07). `folder` rules can therefore route Drive files by their Drive folder. Tests pin the rules for folder files, uploads and rows synced before this phase.**

## Performance

- **Duration:** about 11 min
- **Started:** 2026-12-14T11:53:47Z
- **Completed:** 2026-12-14T12:05:03Z
- **Tasks:** 2
- **Files modified:** 4 (1 created, 3 modified)

## Accomplishments

- `record_entry` has a new keyword `source_path`. It writes the path in the INSERT and in both UPDATEs. The unchanged-content UPDATE sets it too, so a Drive file moved to another folder gets its new path with status `unchanged`.
- `_sync_folder` passes the relative path (`label`). `_sync_drive` passes the Drive label (`<folder path>/<name>`). `upload.add_file` is unchanged and keeps NULL (resolution 6).
- Four Drive tests cover these cases: the stored path, a move with the same bytes and a move with new bytes, `folder: "Meetings/"` through sync and build, a Doc titled `Plan.docx` built as text with the date `2026-11-30`, and a row with no path that is held until the next sync.
- New `tests/test_routing_paths.py` covers three cases. An upload is routed by `source: upload` and never by `folder`. `eng/` is a literal prefix. Folder rows route by their source file id when `source_path` is NULL.
- `src/mnv/routing.py` did not need a change.

## Task Commits

1. **Task 1 (tracer): a Drive file in `Meetings/` reaches the eng store through a `folder` rule**: `3e91856` (feat)
2. **Task 2: uploads, literal prefixes and folder rows synced before this phase**: `815c67a` (test)
3. **Deferred findings**: `8ee50e2` (docs)
4. **Changed-row path test after review**: `0f49432` (test). The changed-content UPDATE had no test behind its `source_path` write. A file moved back to the root with new bytes must now report `changed` and the path `call.vtt`.

The measured `commits: 5` also counts the first docs commit `5b58634`. A closing docs commit records this update.

## Files Created/Modified

- `src/mnv/sources.py`: `source_path` parameter, written in all three statements, passed by folder and Drive sync.
- `tests/test_gdrive.py`: four tests and the helpers `_build_config`, `_build`, `_routing`, `_stored`, `_sync_ok`, `_paths`.
- `tests/test_routing_paths.py`: three tests (the upload test runs twice: relative and absolute prefix).
- `deferred-items.md`: two findings (see Issues Encountered).

## Decisions Made

- `routing.py` was not changed. The plan allows a fix there only when a test shows a gap, and none did.
- The upload test runs with two prefixes. With the plan's `eng/` alone, the test cannot fail when an upload is routed by its absolute path. An absolute path never starts with `eng/`. The `absolute` case uses the upload's real parent folder as the prefix. That case is the one that catches the mutation.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing coverage] The upload test did not pin T-39-23**
- **Found during:** Task 2
- **Issue:** `test_upload_has_no_folder_but_a_source_rule_matches`, as planned, stays green when `_rule_path` returns an upload's absolute source file id. `eng/` is never a prefix of an absolute path. The config accepts an absolute `folder` value, so the threat is real.
- **Fix:** The test is parametrized with `relative` (`eng/`) and `absolute` (the upload's resolved parent folder plus `/`). Both expect rule 2 (`source: upload`) to decide.
- **Files modified:** `tests/test_routing_paths.py`
- **Commit:** `815c67a`

## TDD Gate Compliance

Task 2 (`tdd="true"`) had no failing RED run. The behaviour came from plan 39-01. Like the 39-01 precedent, each test was proved by mutating the code, seeing a test fail, and restoring it:

- `_rule_path` returns the source file id for uploads: `test_upload_has_no_folder_but_a_source_rule_matches[absolute]` fails.
- `_rule_path` reads `source_path` for folder sources: `test_folder_rows_without_a_stored_path_route_by_their_key` fails.
- `_matches` uses a substring test instead of `startswith`: `test_folder_condition_is_a_literal_prefix` fails.
- `_matches` drops the trailing `/` of the rule: `test_folder_condition_is_a_literal_prefix` fails.

Task 1 mutations had the same result:

- The unchanged UPDATE writes NULL: two tests fail.
- Drive sync passes no path: three tests fail.
- The changed-content UPDATE keeps the old path: `test_drive_path_is_stored_on_every_sync` fails (added after review, because the first set of tests stayed green under this mutation).
- A Doc export is parsed with its title: the Doc build test fails with `cannot read ... as DOCX`.

The restored `routing.py` matches HEAD.

## Issues Encountered

- **Doc titled like a `.txt` file (deferred):** `_read_file` sees a Doc export only when the title's suffix differs from `.txt`. A Doc titled `2026-01-05 notes.txt` is parsed with its title as the file name. The build then takes the date `2026-01-05`, not the Drive created time. I checked this with `parse_transcript_bytes`. A fix needs the mime type in the manifest, which is a schema change. 39-RESEARCH.md assumption A5 already accepts this case as harmless, and resolution 6 keeps today's behaviour. Logged in `deferred-items.md`.
- **Slash in a Drive name (deferred):** a Drive name with `/` gives a label that looks like a folder path. See Threat Flags.
- **Flaky test:** `tests/test_command_provider.py` hit the known psutil `SystemError` once in the full suite (`test_timeout_stops_launcher_work_before_queued_command[reparented-session]`). That file passed on rerun (57 passed). Full suite: 1973 passed, 1 known flake, 5 deselected. After the review commit the full suite passed clean: 1974 passed, 5 deselected. `uv run ruff check .`: all checks passed.

## Known Stubs

None.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: spoofing | src/mnv/gdrive.py | A root Drive file named `Meetings/x.vtt` gets the label `Meetings/x.vtt` and matches `folder: "Meetings/"`. Only someone with write access to the synced Drive can choose the name. This was not fixed; it is logged in `deferred-items.md` for the plan 39-07 README. |

T-39-22: `source_path` is stored through `?` parameters only and compared with `str.startswith`. It is never used as a file system path. T-39-23: mitigated and pinned by the `absolute` upload case. T-39-24: pinned by `test_folder_condition_is_a_literal_prefix`. T-39-SC: no package installed.

## Next Phase Readiness

- Plan 39-07 (README) can document `folder` as a literal prefix inside a source, the Drive path form `<folder>/<name>`, and that uploads never match `folder`.

## Self-Check: PASSED

- Files found: src/mnv/sources.py, tests/test_gdrive.py, tests/test_routing_paths.py
- Commits found in HEAD history: 3e91856, 815c67a, 8ee50e2, 5b58634, 0f49432
