---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T04:26:07Z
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
  critical: 3
  warning: 0
  info: 0
  necessity: 0
  total: 3
status: issues_found
---

# Phase 75 (Markdown transcripts) code review

## Summary

The review covered the Markdown reader, its callers, documentation and tests through the latest execution. Direct probes reproduced three failures. The empty metadata block preserved the body.

## Narrative Findings (AI reviewer)

### CR-01 — Blocker in heading detection

**File** `src/mnv/markdown.py:58-73`

Between speakers, `Project: planning` followed by `===` produced a third speaker named Project. The loop stops at a speaker match before it can remove the heading.

**Fix** Give equals underlines priority over speaker detection. Keep the speaker exception for dash separators.

### CR-02 — Blocker in metadata detection

**File** `src/mnv/markdown.py:32-36`

A block with only `tags: [work]` became a speaker named tags. The first-line check treats a valid YAML field as dialogue.

**Fix** Recognize structured YAML values before checking for dialogue. Test metadata with neither override.

### CR-03 — Blocker in separator handling

**File** `src/mnv/markdown.py:19-36`

A leading rule, blank line, First point, blank line, another rule and Second point raised `invalid Markdown front matter`. The parser rejected the scalar before checking the blank line.

**Fix** Treat blank-led prose between rules as body text before rejecting non-mapping YAML. Test both paragraphs.
