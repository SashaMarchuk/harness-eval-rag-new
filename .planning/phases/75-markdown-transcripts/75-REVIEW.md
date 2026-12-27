---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T05:47:48Z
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

The third review confirmed the earlier fixes for metadata, colons in speech and typed scalar replies. All 28 Markdown reader tests passed. One case remains ambiguous because a lowercase speaker name can also be a YAML key.

## Narrative Findings (AI reviewer)

## Warnings

### WR-04 — Lowercase names disappear between thematic breaks

**File:** `src/mnv/markdown.py:38-45`

**Issue:** The reader returns only Ben for `---\n\nana: hello\n\n---\n\nBen: hi\n`. Changing `ana` to `Ana` restores both utterances. The case check overrides the speaker match from `src/mnv/ingest.py:192-238`. The lowercase version is also valid YAML, so the outcome depends on the chosen interpretation of the delimiters.

**Fix:** Prefer speaker lines when blank lines separate both delimiters from the speech and no explicit metadata keys appear. Test lowercase names alongside the existing metadata cases.
