---
phase: 56-judged-evals-and-replay
plan: "01"
status: complete
subsystem: evaluation
tags: [replay, offline, providers]
requires: [55-03]
provides: [replay, stage-runner]
affects: [56-02, 56-03, 56-04, 56-05]
tech-stack:
  added: []
  patterns: [scoped replay, shared structured validation]
key-files:
  created: [tests/test_eval_replay.py]
  modified: [src/mnv/role_chat.py, src/mnv/provider_json.py]
key-decisions: []
requirements-completed: [EVAL-007]
duration: 137s
completed: 2026-12-25
actuals:
  tokens: 4132
  tasks: 3
  commits: 11
  plan_head_before: a144aa047582d1196f60ec920a0bd570ba7ab300
  plan_head_after: 007ff3951155ce27712e2f331b2b188243693473
---

# Phase 56 Plan 01: Replay and stage runner

The chat adapter looks up each request before creating a provider. It validates stored replies through the same schema checks as live replies.

| Plan | Source | Offline evidence | Command | Status |
| --- | --- | --- | --- | --- |
| 01 | EVAL-007 | test_summary_replay returned coverage 1 with both constructors guarded. | `uv run pytest tests/test_eval_replay.py::test_summary_replay -x` | 1 passed. Exit 0. |
| 01 | EVAL-007, CFG-003 | test_record_miss_and_replay covered four roles and two providers. Each miss made zero calls. Recording made two requests including correction. A partial cache made one further request. The fresh replay made zero calls. | `uv run pytest tests/test_eval_replay.py -x` | 17 passed. Exit 0. |
| 01 | EVAL-002, EVAL-007 | test_summary_compare returned zero coverage difference. test_summary_dry_run_and_bad_line counted one judge call and rejected line 3. | `uv run pytest tests/test_eval_replay.py tests/test_retrieval_eval.py tests/test_retrieval_compare.py -x` | 78 passed. Exit 0. |

Provider regression checks passed with 126 tests. Ruff passed on all three files. The shared branch count includes concurrent commits. The replay commits were 7bbae45 (scoped adapter) and 007ff39 (provider and report tests).

## Deviations from Plan

The coordinator implemented the shared runner and owns planning state. The summary executor supplied the coverage slice. The replay tests exercised both changes together.

## Self-Check: PASSED

All three files are tracked and both replay commits are ancestors of the current branch.
