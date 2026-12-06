---
phase: 15
review: 15-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Result-link test can count a link outside the result"
  - id: WR-02
    severity: warning
    disposition: skipped
    title: "Dot-only meeting IDs normalize to other paths"
  - id: WR-03
    severity: warning
    disposition: skipped
    title: "Separate chunks can cite the same displayed second"
open: 0
total: 3
recorded: 2026-12-06T06:18:43.256Z
---

# Phase 15: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 15-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | skipped | 15-REVIEW-FIX.md (not in the current review) |
| WR-03 | warning | skipped | 15-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
