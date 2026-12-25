---
phase: 55
slug: retrieval-evals-and-comparison
status: executed
nyquist_compliant: true
wave_0_complete: true
---

# Phase 55 validation plan

| Plan | Source | Offline evidence |
| --- | --- | --- |
| 01 | EVAL-001, EVAL-002 | Legacy CLI, staged smoke test, help, malformed lines, output and dry-run checks |
| 01 | EVAL-003 | Scoring, exclusion and rebuilt-store tests |
| 02 | EVAL-007 | Comparison and missing-store tests |
| 03 | EVAL-001, EVAL-003, EVAL-007 | Gold parity, live baseline, threshold derivation, CI pass and independent failures |

Run each new test with its implementation task. Use temporary stores, hash and scripted local fixtures. Record actual test names, exit codes and measurements during execution. Check both README examples against disposable fixtures. Finish with the focused files, default pytest, Ruff and strict validation of the active change. The final gate depends on the OpenSpec owner recording the measured thresholds.

## Measurement

Fixture commit 987122f. The public commands used a fresh temporary directory in place of `$index`.

```sh
uv run mnv ingest data --embedder hash --store "$index"
uv run mnv eval retrieval --gold tests/eval/retrieval-gold.jsonl --store "$index" --json
uv run pytest tests/test_retrieval_gate.py -x -s
```

All commands exited 0. The tests `test_gold_parity` and `test_live_baseline` passed. All 20 rows contributed to each metric. No rows were excluded. The full precision means were `recall@5 = 1.0` and `mrr@10 = 0.95`. The first match ranked second for q04 and q19 and first for the other 18 questions.

## OpenSpec owner handoff

The measurement commit a151135 precedes the derivation. The OpenSpec owner recorded the EVAL-007 thresholds in commit 6b6ec45. The active delta matches `recall@5 = 1.0 - 0.10 = 0.90` and `mrr@10 = 0.95 - 0.10 = 0.85`. Group 2 checkboxes await verification.

## Execution evidence

| Source | Tests |
| --- | --- |
| EVAL-001 | test_fixture_matches_canonical_questions, test_gold_parity, test_eval_console_defaults_and_store_override |
| EVAL-002 | test_eval_help, test_invalid_third_line, test_config_hash, test_dry_run, test_config_options_and_formats, test_collection |
| EVAL-003 | test_retrieval_cli, test_rank_two, test_graded_overlap, test_reciprocal_cutoff, test_metric_exclusions, test_exclusions_in_report, test_rechunk_and_types |
| EVAL-007 | test_compare_matches_separate_runs, test_compare_dry_run, test_compare_missing_store, test_compare_redacts_both_configs |
| EVAL-007 | test_live_baseline, test_gate_accepts_equality, test_gate_rejects_independent_regressions, test_pytest_step_runs_pytest |

The CI test accepted equality and rejected 0.8999 for recall and 0.8499 for reciprocal rank independently. The README commands exited 0 on temporary stores. The show output confirmed position 4. The comparison ran on one window and three windows for the weekly sync. Each metric had a difference of 0.00.

| Command | Exit | Result |
| --- | --- | --- |
| `uv run pytest tests/test_retrieval_eval.py::test_retrieval_cli tests/test_eval.py -x` | 0 | 18 passed |
| `uv run pytest tests/test_retrieval_eval.py -x` | 0 | 29 passed before the final exclusion test |
| `uv run pytest tests/test_retrieval_eval.py tests/test_cli_find.py -x` | 0 | 75 passed |
| `uv run pytest tests/test_retrieval_compare.py -x` | 0 | 12 passed |
| `uv run pytest tests/test_retrieval_compare.py tests/test_retrieval_eval.py tests/test_eval.py -x` | 0 | 59 passed |
| `uv run pytest tests/test_retrieval_gate.py tests/test_ci_workflow.py -x` | 0 | 12 passed |
| `uv run pytest tests/test_eval.py tests/test_retrieval_eval.py tests/test_retrieval_compare.py tests/test_retrieval_gate.py -x` | 0 | 64 passed |
| `uv run ruff check .` | 0 | All checks passed |
| `openspec validate add-answers-and-evals --strict` | 0 | Change valid |
| `uv run pytest` | 0 | 2548 passed, 5 model tests deselected. All five retrieval gate cases ran. |
