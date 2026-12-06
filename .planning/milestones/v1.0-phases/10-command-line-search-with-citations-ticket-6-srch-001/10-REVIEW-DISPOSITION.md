---
phase: 10
review: 10-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Query word order can reverse tied results"
  - id: IN-01
    severity: info
    disposition: skipped
    title: "A foreign index can pass JSON parsing and fail during search"
  - id: IN-02
    severity: info
    disposition: skipped
    title: "Citation fields can contain terminal control characters"
open: 0
total: 3
recorded: 2026-12-06T00:48:31.289Z
---

# Phase 10: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 10-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | skipped | 10-REVIEW-FIX.md (not in the current review) |
| IN-02 | info | skipped | 10-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
