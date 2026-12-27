---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T05:46:42Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - README.md
  - src/mnv/config.py
  - src/mnv/ingest.py
  - src/mnv/markdown.py
  - tests/test_cli_add.py
  - tests/test_cli_ingest.py
  - tests/test_cli_sync.py
  - tests/test_ingest_markdown.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 75 Markdown transcripts

## Summary

The second review confirmed both fixes. All 26 Markdown reader tests passed. A separate probe found that YAML converts some spoken words into typed values and the reader loses the first speaker.

## Narrative Findings (AI reviewer)

## Warnings

### WR-03 — YAML scalar conversion drops an utterance

**File:** `src/mnv/markdown.py:30-43`

**Issue:** The input `---\n\nAna: yes\n\n---\n\nBen: hi\n` returns only Ben. The same happens with `Ana: 42`. YAML converts the replies to a boolean or integer. The string check then treats the entire opening block as metadata.

**Fix:** Check the original speaker lines before relying on YAML scalar types for blank-delimited blocks. Keep structured values and lowercase metadata keys separate. Add cases for `yes` and `42` to the thematic break test.
