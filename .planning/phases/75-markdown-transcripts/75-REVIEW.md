---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T07:09:17Z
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
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 75 Markdown transcripts

## Summary

The review covered the Markdown reader, file selection, command tests and README. The earlier lowercase key ambiguity remains documented in the fix log. A standard heading exposes a separate loss of speech.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01 — A heading before speech hides the speaker

**File:** `src/mnv/markdown.py:28-45` and `src/mnv/markdown.py:56-62`

**Issue:** The speaker check sees the heading while YAML skips it as a comment. Parsing `---\n\n# Notes\n\nAna: hello\n\n---\n\nBen: hi\n` returned only Ben on line 9. Removing the final reply raised `EmptyTranscriptError`. Changing the first reply to `status: ok` raised `ValueError` instead.

**Fix:** Skip comment lines when locating the first candidate speaker for both checks. Keep the existing metadata checks. Exercise both replies with the heading and assert the speaker names and source lines.
