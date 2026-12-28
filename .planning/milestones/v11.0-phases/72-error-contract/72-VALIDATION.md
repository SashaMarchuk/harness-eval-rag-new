---
phase: "72"
slug: error-contract
status: planned
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 72 | Validation strategy

| Task | Reference | Evidence |
|---|---|---|
| 1 | ONB-003, CFG-003 | Parser and dispatch probes in both modes, including evaluation and synthetic secrets |
| 2 | SRC-003, ENR-002, COL-006 | Mixed runs with separate counts for statuses, diagnostics, warnings and successes |
| 3 | ONB-003, D3, D4 | Compare registered names with table keys. Run every case in both modes and check README examples |

Run focused checks after each task. Finish with offline pytest, Ruff and strict OpenSpec validation. Keep the existing ranking expectation. Revert only phase commits for rollback.
