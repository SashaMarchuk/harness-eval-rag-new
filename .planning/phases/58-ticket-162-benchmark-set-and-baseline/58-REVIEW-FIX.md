---
phase: 58
fixed_at: 2026-12-26T08:24:38Z
review_path: .planning/phases/58-ticket-162-benchmark-set-and-baseline/58-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 58 benchmark review fixes

CR-01 (ambiguous questions) fixed. The fare question now specifies west. Each gathering question names its garden.

WR-01 (evidence mismatch) fixed. The revised questions ask about the rehearsal pause, the proposed narrator and the location of the tubes.

Both fresh offline runs scored all 240 queries. The updated baseline records each run's metrics and configuration hash. The default recall@5 was 0.5625. The hash run scored 0.4666666666666667 on recall@5 and 0.3915839947089947 on mrr@10.
