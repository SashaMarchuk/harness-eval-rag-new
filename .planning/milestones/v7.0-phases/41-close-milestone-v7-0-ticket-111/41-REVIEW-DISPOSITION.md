---
phase: 41
review: 41-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: skipped
    title: "STO-002 is ticked, but MCP queries on an openai store skip the prefix check, and no issue tracks this"
  - id: IN-01
    severity: info
    disposition: skipped
    title: "The hand-written Purpose of the collections spec overstates routing"
  - id: IN-02
    severity: info
    disposition: skipped
    title: "SEM-005 cites EVAL-003, which no canonical spec defines yet"
open: 0
total: 3
recorded: 2026-12-14T21:50:58.875Z
---

# Phase 41: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | skipped | 41-REVIEW-FIX.md |
| IN-01 | info | skipped | 41-REVIEW-FIX.md |
| IN-02 | info | skipped | 41-REVIEW-FIX.md |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
