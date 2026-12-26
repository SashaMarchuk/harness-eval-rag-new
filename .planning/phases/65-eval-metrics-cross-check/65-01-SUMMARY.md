---
phase: 65-eval-metrics-cross-check
plan: "01"
status: blocked
---

# Metrics cross-check execution

Task 1 completed in 72e3cf4 (reference benchmark). The runner dispatches optional scorers and fingerprints inputs for the metrics area. The reference report in `bench/results/metrics/current.json` matched the independent retrieval CLI on every question and overall. A replay matched all stable fields. See `docs/audit/metrics.md` for measurements and registry findings.

Task 2 stopped at the human verification checkpoint. The package check returned SUS for ranx 0.3.21, pytrec-eval 0.5 and ir-measures 0.4.3. All three human verdicts are pending. No candidate packages were installed. Task 3, the library comparisons and the D4 decision remain pending.

## Checks

- `uv run pytest bench/test_metrics.py bench/test_run.py -x` passed 5 tests.
- `uv run pytest bench -x` passed 12 tests.
- `uv run pytest` passed 2673 tests with 5 model tests deselected.
- `uv run ruff check .` passed after correcting the adapter export.
- `openspec validate --all --strict` passed 23 items.
- The protected paths matched 792ac990 (starting revision).
