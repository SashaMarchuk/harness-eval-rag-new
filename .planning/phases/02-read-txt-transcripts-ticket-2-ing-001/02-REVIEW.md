---
phase: 02-read-txt-transcripts-ticket-2-ing-001
reviewed: 2026-12-05T19:42:17Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/mnv/ingest.py
  - tests/test_ingest_txt.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 02 Code Review Report

## Summary

Reviewed the transcript parser and its tests against ING-001 and the phase plan. The directory reader can abort when inspecting an entry it should ignore.

## Narrative Findings (AI reviewer)

### WR-01: An unrelated directory entry can abort transcript ingestion

**Severity** — WARNING

**File:** `src/mnv/ingest.py:55`

**Issue:** The filter calls `Path.is_file()` before checking the suffix. On Python 3.12, a `.vtt` symlink pointing into a directory without search permission raises `PermissionError` during that check, so the reader fails even when there is a readable `.txt` transcript beside it. Reproduced with a synthetic directory containing `ok.txt` and `ignored.vtt`.

**Fix:** Check `p.suffix == ".txt"` before `p.is_file()`. Add a regression test that makes the file-type check fail for a non-`.txt` entry so the test is independent of runtime permission handling.
