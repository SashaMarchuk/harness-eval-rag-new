---
phase: 41-close-milestone-v7-0-ticket-111
plan: 01
subsystem: planning
tags: [openspec, milestone-close, v7.0, archive]
status: complete
requires: []
provides:
  - openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/
  - openspec/specs/collections/spec.md
  - .planning/milestones/v7.0-REQUIREMENTS.md
  - .planning/milestones/v7.0-phases/
affects: [41-02, 41-03, 41-04]
tech-stack:
  added: []
  patterns: ["openspec archive owns the canonical specs; only the new Purpose line is hand-written", "phase records move with git mv only (R100)"]
key-files:
  created:
    - openspec/specs/collections/spec.md
    - openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md
    - .planning/milestones/v7.0-REQUIREMENTS.md
  modified:
    - openspec/specs/layers/spec.md
    - openspec/specs/semantic-search/spec.md
    - openspec/specs/store/spec.md
  deleted:
    - .planning/REQUIREMENTS.md
    - openspec/changes/add-collections-and-hybrid-search/ (moved to the archive folder)
  moved:
    - .planning/phases/{38,39,39.1,40}-* -> .planning/milestones/v7.0-phases/
decisions:
  - "The archived change folder is openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search (run date 2026-12-15); plans 41-02 to 41-04 link this exact path"
  - "STO-002 and COL-001 to COL-004 ticked in v7.0-REQUIREMENTS.md per orchestrator decision 2; the MCP prefix gap of STO-002 is recorded as debt by plan 41-02"
  - "LAY-002 index line points at the archived layers delta, because the archive removes LAY-002 from the canonical layers spec"
metrics:
  duration: 3min
  completed: 2026-12-15
  tasks: 3
  files: 98
actuals:
  tokens: 10000
  tasks: 3
  commits: 3
plan_head_before: c01dc822d626101f9bb2e67058726ed4fda1d69f
plan_head_after: f91de66db5128f173bb20fa4d153ae7f9cf26612
---

# Phase 41 Plan 01: Archive the v7.0 OpenSpec change and the phase records Summary

The change `add-collections-and-hybrid-search` is archived into the canonical specs. Strict validation now fails only on the three allowed length warnings (EMB-001, STO-001, STO-002). The v7.0 requirement index is archived with 19 ticked IDs. Phases 38, 39, 39.1 and 40 moved byte-identical into `.planning/milestones/v7.0-phases/`.

## Archive folder (for plans 41-02 to 41-04)

`openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/`

## Tasks

| Task | Name | Commit | Key files |
| ---- | ---- | ------ | --------- |
| 1 (tracer) | Archive the OpenSpec change and match the AC1 validation result | 0182012 | openspec/specs/collections/spec.md, openspec/specs/{layers,semantic-search,store}/spec.md, openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/ |
| 2 | Write the v7.0 requirement index archive, remove the live index | f8469cb | .planning/milestones/v7.0-REQUIREMENTS.md, .planning/REQUIREMENTS.md (removed) |
| 3 | Move phases 38, 39, 39.1 and 40 into the v7.0 phase archive | f91de66 | .planning/milestones/v7.0-phases/ (84 R100 renames) |

## Verification

- Task 1: `openspec archive` exited 0 with `Totals: + 13, ~ 5, - 1, → 0` and "Task status: ✓ Complete". `openspec validate --all --strict` prints `Totals: 16 passed, 2 failed (18 items)`, only `✗ spec/embeddings` and `✗ spec/store`, and three "very long (>500 characters)" warnings. Check script: no FAIL for 1a, 1b, 1c, 1d or 8. Tracer gate re-run on the committed state passed, so the plan expanded.
- Task 2: check script prints no FAIL for 2d, 2b REQUIREMENTS or 3c requirements-left. IDs and titles match the old index line for line. `SHALL|MUST` count is 0.
- Task 3: `git diff -M --name-status origin/main` over the old and new paths lists 84 R100 entries and nothing else. Check 2e prints no FAIL. `.planning/phases/` holds only phase 41.
- `tests/test_no_local_paths.py`: 2 passed. No change under `src/`, `tests/`, `README.md`, `pyproject.toml`, `uv.lock` or the two milestone-8 change folders.

Check-script FAIL lines for 2a, 2b (audit, roadmap), 2c, 3a, 3b, 3c (project), 6 and 7 remain. Plans 41-02 to 41-04 own them.

## Deviations from Plan

The plan tasks ran as written. One bookkeeping fix:

**1. [Rule 1 - Bug] STATE.md position left stale by the state tool**
- **Found during:** state updates after Task 3
- **Issue:** `state.advance-plan` declined with `plans_outstanding`, and the move of phases 38 to 40 made the tool set `total_plans: 4` while `completed_plans` stayed 25. The body still said "Plan: 4 of 4 (39.1-04 ...)".
- **Fix:** Hand-set `completed_plans: 1`, the Current Position block to "Plan: 2 of 4" and `last_activity_desc` to phase 41 plan 01. Plan 41-04 rewrites STATE.md at the close.
- **Files modified:** .planning/STATE.md

Note: git records the archived `tasks.md` as a delete plus an add, not a rename. The 8 ticked boxes changed enough lines to fall below rename detection. The content is the ticked original.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: openspec/specs/collections/spec.md
- FOUND: openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md
- FOUND: .planning/milestones/v7.0-REQUIREMENTS.md
- FOUND: .planning/milestones/v7.0-phases/40-keyword-and-hybrid-search/40-VERIFICATION.md
- FOUND commits: 0182012, f8469cb, f91de66
