---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
reviewed: 2026-12-25T10:21:11Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/enrich.py
  - src/mnv/enrich_items.py
  - tests/test_enrich_cache.py
findings:
  critical: 2
  warning: 0
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 50 Code Review Report

## Summary

Two forms of permanently invalid item still prevent replay under a zero-call budget. Each case used the recorded CLI provider and the speaker/text edit from the new regression. In both cases the rendered prompt stayed identical. Each preview reported `Planned 2 calls, 256 input tokens`.

## Narrative Findings (AI reviewer)

### Critical Issues

#### CR-01: Nonpositive utterance positions prevent cache reuse

**Severity:** BLOCKER

**File:** `src/mnv/enrich_items.py:85-88`

**Issue:** A decision citing positions −1 through 1 takes the transcript-dependent rejection path. The store assigns positions starting at 1 in `src/mnv/layers.py:172`. No transcript edit can make this citation valid. The resulting cache miss prevents publication of the sibling valid decision under a zero-call budget.

**Fix:** Treat a nonpositive endpoint as permanent. Keep positive positions beyond the current meeting transcript-dependent. Add a nonpositive endpoint case to the boundary replay regression.

#### CR-02: Transcript checks can conceal permanently missing fields

**Severity:** BLOCKER

**File:** `src/mnv/enrich_items.py:87-96`

**Issue:** A decision with both bounds set to 999 and no text fails the range lookup before the validator checks its text. Even if the meeting grows to 999 utterances, that decision can never pass validation. The same ordering problem affects a commitment with an absent person and malformed optional fields at lines 112–118. The decision case reproduced the two-call estimate and prevented zero-budget replay.

**Fix:** Determine whether the raw item satisfies its structural requirements independently of transcript evidence. Preserve the existing diagnostic precedence if needed. Add a replay case combining a missing text field with positive out-of-range bounds.
