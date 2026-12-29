---
phase: 96-webvtt-sub-second-times
reviewed: 2026-12-29T02:11:30Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - bench/readers_report.py
  - src/mnv/ingest.py
  - tests/test_cli_show.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 96 code review

## Summary

Reviewed the reader, tests and audit generator against SRC-011 and the lead's float precision decision. The Teams test uses the original fixture and checks the CLI output. The boundary tests check reader selection and query stored values directly. The audit generator matches the report.

## Narrative Findings (AI reviewer)

No findings. In `src/mnv/ingest.py`, the merge retains the first cue's start and source line. Whisper uses the original float for the floor operation, independently of the rounded millisecond clock. The finite-value check prevents an infinite start from reaching the floor operation. The regression checks both texts, the missing first time and the second start through ingestion.

The earlier verification predates the float change. Its decimal result for the long literal no longer applies under the lead's precision limit.
