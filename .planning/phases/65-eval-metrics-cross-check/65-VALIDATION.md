---
phase: "65"
slug: eval-metrics-cross-check
status: planned
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Metrics audit validation

| Reference | Evidence to inspect during execution |
|---|---|
| BEN-003, Missing package | Offline adapter tests with a missing module and a fake scorer |
| BEN-003, Reported numbers | Compare question IDs, ranking fingerprints, tag counts and cost keys across reports |
| BEN-004, Metrics cross-check | Compare CLI rows and aggregates against the reference and library results. Trace discrepancies to cited definitions. |
| BEN-004, D3 and D5 | Check package provenance, commands, run metadata and explanations for missing values. Replay one command and compare stable fields. |
| BEN-003, Paired comparison and D4 | Reproduce each comparison twice. Check interval endpoints and cost changes against the decision using unrounded values. |

Run focused offline tests after the runner change. Before sign-off run the full offline suite, the separate bench tests, Ruff and strict OpenSpec validation. Compare protected paths against the starting revision.

- [ ] Focused and full checks pass.
- [ ] All audit evidence reviewed.
