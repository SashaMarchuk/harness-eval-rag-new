---
phase: 19
review: 19-REVIEW.md
titles: json
findings:
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "An empty host exposes the listener on all interfaces"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "An inherited worker setting prevents startup"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "The parser accepts out-of-range ports"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The test can pass when Uvicorn receives a different app"
open: 0
total: 4
recorded: 2026-12-06T07:27:21.059Z
---

# Phase 19: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | 19-REVIEW-FIX.md (not in the current review) |
| WR-01 | warning | fixed | 19-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 19-REVIEW-FIX.md (not in the current review) |
| WR-03 | warning | fixed | 19-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
