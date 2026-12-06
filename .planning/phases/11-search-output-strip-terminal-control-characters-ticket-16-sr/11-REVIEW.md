---
phase: 11-search-output-strip-terminal-control-characters-ticket-16-sr
reviewed: 2026-12-06T01:43:42Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/mnv/search.py
  - tests/test_cli_search.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 11 Code Review Report

## Summary

Reviewed the output formatter and the CLI regression test. The formatter replaces the entire C0, DEL and C1 ranges in each of the three transcript-derived fields. The CLI writes hits through this formatter. The change leaves search, snippet construction and indexing behavior intact.

## Narrative Findings (AI reviewer)

### WR-01 — ESC in the fixture filename prevents the test from running on Windows

**File:** `tests/test_cli_search.py:137`

The fixture puts U+001B in a real filename. Windows rejects C0 characters in filenames, so the fixture fails during file creation and never exercises the search command. Use the C1 form of CSI (U+009B) in the filename and retain the ESC sequences in the transcript body. Keep the exact stdout and control-character assertions.
