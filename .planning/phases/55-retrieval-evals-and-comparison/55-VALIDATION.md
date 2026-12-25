---
phase: 55
slug: retrieval-evals-and-comparison
status: draft
nyquist_compliant: false
wave_0_complete: false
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

The measurement commit a151135 precedes the derivation. For EVAL-007, the OpenSpec owner needs to record `recall@5 = 1.0 - 0.10 = 0.90` and `mrr@10 = 0.95 - 0.10 = 0.85` in the active delta on this branch. Group 2 checkboxes await verification.
