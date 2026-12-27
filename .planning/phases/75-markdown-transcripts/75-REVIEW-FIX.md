---
phase: 75-markdown-transcripts
fixed_at: 2026-12-27T03:10:20Z
review_path: .planning/phases/75-markdown-transcripts/75-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 75 (Markdown transcripts) review fixes

Commit ecb2361 (Markdown text preservation) resolved both findings.

- CR-01 (lost speaker) fixed. The reader keeps both speakers between standalone separators. The regression test checks lines 3 and 7.
- CR-02 (lost hashtag) fixed. Markdown now extracts headings once. The regression test checks both paragraphs and the fallback title.

The focused run passed 24 tests, including the plain text title test.
