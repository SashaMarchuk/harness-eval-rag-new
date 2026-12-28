---
phase: 89-ticket-178-synthetic-generator-and-scale-floors
plan: "01"
status: complete
requirements-completed: [QLT-001, QLT-002]
---

# Synthetic scale measurements

The [audit](../../../docs/audit/scale.json) preserves both reports from GitHub Actions run 52209414820 on measurement commit a08429bb73d88fb631c3068cd371fd4bf8e1fc9e. Both used the same Ubuntu runner class, seed and original-language store. The 1,000-meeting run processed ten edits and reported 990 unchanged.

The [workflow](../../../.github/workflows/scale.yml) applies design D3 to the smaller report. Manual dispatch collects both sizes. The [README](../../../README.md#synthetic-scale-measurements) describes reproduction. The operator reviews the final workflow.

All ten offline scale tests passed. The comparison passed on the hosted report. Each limit passed at equality or the largest whole byte below it and failed above it. Ruff and all 26 OpenSpec checks passed.
