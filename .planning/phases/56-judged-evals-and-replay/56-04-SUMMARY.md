---
phase: 56-judged-evals-and-replay
plan: "04"
status: complete
subsystem: evaluation
tags: [extraction, offline]
requires: [56-01]
provides: [extraction_eval]
affects: [56-05]
tech-stack:
  added: []
  patterns: [stored enrichment]
key-files:
  created: [src/mnv/extraction_eval.py, tests/test_eval_extraction.py, tests/eval/extraction-gold.jsonl]
  modified: []
key-decisions: []
requirements-completed: [EVAL-006]
duration: 68s
completed: 2026-12-25
actuals:
  tokens: 1896
  tasks: 2
  commits: 3
  plan_head_before: 6201f61aaee938828a5a612e17430527b7e3fb73
  plan_head_after: 6d625235a6d07f0e81d744002ce91ac185524e1f
---

# Phase 56 Plan 04 — extraction evaluation

The evaluator matches stored items with exact fractions and reports pooled scores.

| Plan | Source | Offline evidence | Command | Status |
| --- | --- | --- | --- | --- |
| 04 | EVAL-006, ENR-003 | test_overlap_too_small rejected 2/6. test_competing_ranges accepted 1/2 and checked duplicate and competing spans. test_store_scores_and_aggregation measured 4/7 micro F1 and counted one quote exclusion. | `uv run pytest tests/test_eval_extraction.py -x` | 9 then 20 passed. Exit 0. |

Ruff passed on both Python files. The shared branch count includes concurrent work. Task commits were 53a86e1 (range matcher) and 6d62523 (store scoring).

## Deviations from Plan

The phase coordinator owns shared planning state.

## Self-Check: PASSED

All three files are tracked and both task commits are ancestors of the current branch.
