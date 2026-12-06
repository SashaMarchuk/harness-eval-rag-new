---
phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003
fixed_at: 2026-12-06T06:18:32Z
review_path: .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/15-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 1
skipped: 2
status: partial
---

# Phase 15 Code Review Fix Report

## Fixed Issues

### WR-01: Result-link test can count a link outside the result

**Files modified** `tests/test_web.py`

**Commit** `cb913814a2305ef805cfa2c4e5fc4b65f44aaa76`

**Applied fix** The test parser tracks the open result and assigns links outside it no owner. A focused parser check confirmed that an anchor placed after the last result no longer satisfies link ownership.

## Skipped Issues

### WR-02: Dot-only meeting IDs normalize to other paths

**File** `src/mnv/web.py:54`

**Reason** Declined. Supporting these filenames in browser navigation requires an additional meeting URL or an ID encoding contract beyond the existing meeting route selected for this ticket.

### WR-03: Separate chunks can cite the same displayed second

**File** `src/mnv/web.py:66`

**Reason** Declined. Phase 15 decisions D-03 and D-05 select the first utterance within each whole second. The phase context explicitly defers cross-chunk collisions, which require carrying the exact utterance identity.
