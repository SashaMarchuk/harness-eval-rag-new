---
phase: 85
slug: ticket-174-reader-input-limits
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 85 validation

Use the default offline test profile. Plan 01 creates tests/test_reader_limits.py before implementation. Extend it before each subsequent task. Run the task's automated command after each change and the full phase gate before completion.

| Task | Reference | Evidence | Status |
|---|---|---|---|
| 85-01-01 | SEC-001 Oversized file, ONB-003 | CLI, manifest, cache and repeat run | Pending |
| 85-01-01 | CFG-001, SEC-001 | Configuration matrix and README parity | Pending |
| 85-02-01 | SEC-001 Compressed bomb | Archive counters and elapsed time | Pending |
| 85-02-01 | SEC-001 Deep JSON | Nesting and escaping cases | Pending |
| 85-02-01 | SEC-001, ONB-003 | Line length, equality, reader matrix and Drive | Pending |
| 85-03-01 | SEC-001, ONB-003 | Direct and cached entry points | Pending |
| 85-03-01 | Ticket 174 | Focused cases, full offline pytest, Ruff and strict OpenSpec validation | Pending |

## Source audit

Roadmap phase 85 and the SEC-001 index map to all three tasks. Research maps configuration and folder sync to task 1, format dispatch and Drive to plan 02 task 1, and remaining callers to plan 03 task 1. No separate context file exists. The ticket supplies the milestone placement, boundaries and scope. No manual checks or external services are needed.
