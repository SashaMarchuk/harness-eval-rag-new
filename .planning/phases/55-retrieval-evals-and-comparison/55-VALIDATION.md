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
