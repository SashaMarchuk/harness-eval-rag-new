---
phase: 23-meeting-layer
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/mnv/layers.py
  - tests/test_meeting_layer.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
status: clean
---

# Phase 23 code review

Reviewed the meeting builder and its tests against LAY-003. Traced title fallback, date parsing, participant order, duration, segment links and the embedding input through the public builder. The existing two-layer entry point retains its return shape.

## W1 — Summary ties could select a later turn (fixed)

A seven-turn hash fixture gave six turns the same mathematical score. Normalizing the centroid introduced rounding differences, so the summary selected turns 1, 3 and 6 instead of 1, 2 and 3. The regression test failed on the execution commit.

The fix scores each turn against the vector sum. For a nonzero sum this drops a common positive scale factor from every score. A zero sum still gives every turn a score of zero. The stable sort therefore retains chronological order for the reproduced tie.

Re-review compared the fixed ranking with an independent scorer using Python's math.fsum on 32 deterministic meetings of lengths 1 through 32. All summaries matched. The regression passed, as did all 16 meeting-layer tests. The full suite passed with 488 tests and 2 opt-in model tests deselected. Ruff and git diff --check passed. All findings are resolved.
