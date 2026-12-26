---
phase: 65-eval-metrics-cross-check
reviewed: 2026-12-26T13:09:15Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - bench/candidates/metrics/current.py
  - bench/candidates/metrics/measures.py
  - bench/candidates/metrics/projection.py
  - bench/candidates/metrics/rx.py
  - bench/candidates/metrics/trec.py
  - bench/results/metrics/current.json
  - bench/results/metrics/measures.json
  - bench/results/metrics/rx.json
  - bench/results/metrics/trec.json
  - bench/run.py
  - bench/test_metrics.py
  - docs/audit/metrics.md
findings:
  critical: 2
  warning: 0
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 65: Code Review Report

**Reviewed:** 2026-12-26T13:09:15Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

The four reports match on all 240 fingerprints. Each alternative differs on 31 rows. Two edge cases affect other valid inputs.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Empty judgments break scoring and exclusion counts

**File:** `bench/run.py:77`, `bench/candidates/metrics/trec.py:14`, `bench/candidates/metrics/rx.py:12`, `bench/candidates/metrics/measures.py:20`

**Issue:** The gold reader accepts an empty list. With one hit and no judgments, pytrec_eval raises KeyError for q, ranx raises TypingError and ir-measures returns four zeros. The reference excludes all four scores. The comparison rejects a null paired with zero.

**Fix:** Route empty judgments to the reference scorer before calling any library. Test that the custom scorer receives only judged rows and that exclusions match.

### CR-02: Empty rankings crash ranx

**File:** `bench/candidates/metrics/rx.py:12`

**Issue:** A single unit judgment and an empty ranking caused a Numba TypingError in ranx 0.3.21. The library tries to sort a one-dimensional empty array as a two-dimensional array.

**Fix:** Handle empty hits alongside empty judgments in the runner. Use the reference scorer for those rows and test that a judged miss yields four zeros.

---

_Reviewed: 2026-12-26T13:09:15Z_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
