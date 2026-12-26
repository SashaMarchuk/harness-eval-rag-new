---
phase: "64"
slug: reranking-audit
status: planned
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Phase 64 — Validation strategy

| Source | Task | Evidence |
|---|---|---|
| ANS-003, CFG-007, CFG-008 | 01.1 | Offline command fixture and ordered spans |
| BEN-003, D3 | 01.2 | Adapter tests and missing package CLI |
| BEN-004, D5 | 02.1 | Saved reports and run provenance |
| BEN-003, D4 | 02.2 | Comparison transcripts and recommendation |
| Context D-04, D-05 | 02.3 | Replay, independent decision check and offline gates |

Run the focused tests before each adapter commit. Run the full offline suite after each wave. Keep the manual replay separate. Record evidence in the summaries and check each row before signing off.
