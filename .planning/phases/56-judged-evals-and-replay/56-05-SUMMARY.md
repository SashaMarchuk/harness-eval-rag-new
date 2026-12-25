---
phase: 56-judged-evals-and-replay
plan: "05"
status: complete
subsystem: evaluation
tags: [ci, replay, offline]
requires: [56-01, 56-02, 56-03, 56-04]
provides: [stage CLI, offline CI fixtures]
affects: []
tech-stack:
  added: []
  patterns: [scripted provider recording]
key-files:
  created: [tests/test_eval_ci.py, tests/eval/replay/replies.jsonl]
  modified: [src/mnv/cli.py, src/mnv/retrieval_eval.py, README.md]
key-decisions: [Use a synthetic launch meeting with one window and one quote]
requirements-completed: [EVAL-007]
completed: 2026-12-26
---

# Phase 56 Plan 05 — CLI integration and CI

The shared runner handles all four stages. The default suite builds two hash stores and uses six recorded replies. The existing retrieval gate still reads the live corpus.

| Plan | Source | Offline evidence | Command | Status |
| --- | --- | --- | --- | --- |
| 05 | EVAL-002, EVAL-007 | All three stages returned reports with provider constructors blocked. The missing answer reply named its key. Invalid rows failed on line 3. | `uv run pytest tests/test_eval_ci.py tests/test_eval.py tests/test_retrieval_compare.py -x` | 47 passed, 2 deselected. Exit 0. |
| 05 | EVAL-001, EVAL-003, EVAL-007 | Live baseline, equality and both independent failure cases passed. | `uv run pytest tests/test_eval_ci.py tests/test_retrieval_gate.py tests/test_retrieval_compare.py tests/test_ci_workflow.py -x` | 42 passed. Exit 0. |
| 05 | CFG-001, CFG-002 | The table matches all eight answer defaults and the chat role defaults. | `uv run pytest tests/test_config_docs.py -x` | 14 passed. Exit 0. |

Implementation commit 7d2a321 (CLI integration and offline CI). The execution branch stayed on the harness branch.

## Final gates

uv run pytest tests/test_eval*.py tests/test_retrieval*.py tests/test_ci_workflow.py -x — exit 0. 166 passed, 2 deselected.
uv run pytest — exit 0. 2643 passed, 5 deselected.
uv run ruff check . — exit 0. All checks passed.
openspec validate add-answers-and-evals --strict — exit 0. Change 'add-answers-and-evals' is valid.
