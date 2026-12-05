---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
reviewed: 2026-12-05T21:23:18Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/mnv/ingest.py
  - tests/test_ingest_vtt.py
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 07 Code Review

## Narrative Findings (AI reviewer)

### WR-01 Unicode separators can end a cue early

`src/mnv/ingest.py:86` uses `splitlines()`, which treats U+2028 and other
Unicode characters as line boundaries. Two such separators in ordinary
cue text produce an empty line and split the cue. WebVTT recognizes
CRLF, LF, and CR as line terminators. Normalize those endings before
splitting into blocks. [WebVTT line terminators](https://www.w3.org/TR/webvtt1/#webvtt-line-terminator)

### WR-02 Metadata prefix matching skips valid cue identifiers

`src/mnv/ingest.py:100` treats identifiers like `STYLE review` and
`REGION notes` as metadata. The style and region header syntax allows
only whitespace after the keyword. Keep prefix matching for `NOTE`,
which accepts inline comment text, and match the other headers exactly.
[WebVTT file structure](https://www.w3.org/TR/webvtt1/#file-structure)
