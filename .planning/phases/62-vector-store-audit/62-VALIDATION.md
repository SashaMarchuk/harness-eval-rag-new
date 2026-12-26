---
phase: 62
slug: vector-store-audit
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Validation strategy

Run the focused checks after each task. Reserve cached model runs for manual execution. Use fresh processes for cost samples.

| Task | Reference | Check | Status |
|---|---|---|---|
| 62-01-01 | BEN-003, SEM-001 | uv run pytest bench/test_store_bench.py bench/test_run.py -x | pending |
| 62-01-02 | BEN-004, D3, D5 | Replay the commands in docs/audit/store.md and inspect each JSON | pending |
| 62-01-03 | BEN-003, BEN-004, D4 | Repeat one command and recompute all comparisons | pending |

Task 1 creates the offline tests. Task 3 runs the full suite, lint and strict spec validation. Record evidence in the execution summary.
