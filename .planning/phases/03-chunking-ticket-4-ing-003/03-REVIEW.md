---
phase: 03-chunking-ticket-4-ing-003
reviewed: 2026-12-05T18:58:56Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/mnv/chunking.py
  - tests/test_chunking.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 03 Code Review Report

## Summary

The grouping logic keeps an oversized utterance alone, including when either neighbor has zero words. The weekly sync test condition does not apply because `main` has no plain-text reader. The public time annotations are narrower than the timestamps the transcript format can represent.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Fractional cue starts fall outside the declared timestamp contract

**File:** `src/mnv/chunking.py:19-30`

**Issue:** The input protocol and output chunk annotate `start_seconds` as `int`. The supplied WebVTT sample contains starts such as `24.500` seconds (`data/2026-11-17-incident-retro.vtt:9`). ING-002 and ING-003 preserve the cue start through to a chunk's first utterance. Python passes the original value through at runtime, so a protocol-aware caller would reject a reader object annotated with `float`, and an output caller would incorrectly see an `int` type.

**Fix:** Annotate input and output `start_seconds` as `int | float`. Extend the first-start regression to assert that a fractional value survives unchanged.
