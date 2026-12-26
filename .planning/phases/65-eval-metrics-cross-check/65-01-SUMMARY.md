---
phase: 65-eval-metrics-cross-check
plan: "01"
status: complete
---

# Metrics cross-check execution

Task 1 completed in 72e3cf4 (reference benchmark). The runner dispatches optional scorers and fingerprints inputs for the metrics area. The reference report in `bench/results/metrics/current.json` matched the independent retrieval CLI on every question and overall. A replay matched all stable fields. See `docs/audit/metrics.md` for measurements and registry findings.

Task 2 resumed with the operator’s approval for the three pinned releases. The substitute check flagged unknown download counts. All imports succeeded.

Task 3 added the adapters, projection tests and results in 9ac4146 (library cross-check). The runner now resolves installed size for pinned names. The audit in 8ea2139 (paired comparisons) documents all 31 differences and the decision to keep current under D4. The trec replay matched all stable fields. Each comparison ran twice with identical output. The shared area requirement remains open for other audits.
