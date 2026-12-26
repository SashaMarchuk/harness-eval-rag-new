---
phase: "63"
slug: lexical-search-and-fusion-audit
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Phase 63 validation strategy

| Reference | Evidence | Check |
|---|---|---|
| BEN-003 | Loader boundary, missing packages, span parity | `uv run pytest bench/test_run.py -x` |
| BEN-004 group 6 | New offline fixtures for rank ties, empty lists, punctuation, tuning isolation and frozen weight | `uv run pytest bench/test_lexical_fusion.py -x` |
| BEN-003, D4 | Paired comparisons, undefined changes, threshold boundaries and tie order | `uv run pytest bench/test_compare.py bench/test_lexical_fusion.py -x` |
| BEN-004, D5 | Manual cached CPU runs, fresh replay, exact rows, exclusions, aggregate and tags, separate cost review | Compare saved JSON and repeat each reference-first comparison against the report |

Run focused tests per task. Run `uv run pytest` and `uv run pytest bench` per wave. Finish with Ruff, strict OpenSpec validation and a diff against the starting revision for protected files. Record unavailable measurements and their causes. Keep manual model runs outside CI.
