---
phase: 75-markdown-transcripts
fixed_at: 2026-12-27
review_path: .planning/phases/75-markdown-transcripts/75-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 75 (Markdown transcripts) review fixes

Commit 4b2c6dd (Markdown parsing fixes) resolved the three findings in the current review.

- CR-01 (heading with a colon) fixed. An equals underline takes precedence over speaker detection. The test checks the title and both speakers.
- CR-02 (structured metadata) fixed. A list-valued field stays out of the transcript. A block of strings matching speaker lines retains speaker precedence when both overrides are absent.
- CR-03 (prose between rules) fixed. The reader keeps both paragraphs when a blank follows the opening rule.

The follow-up review passed all 30 focused reader and command tests. No findings remain open.

## Previous review

Commit ecb2361 (Markdown text preservation) resolved both earlier findings.

- CR-01 (lost speaker) fixed. The reader keeps both speakers between standalone separators. The regression test checks lines 3 and 7.
- CR-02 (lost hashtag) fixed. Markdown now extracts headings once. The regression test checks both paragraphs and the fallback title.

The focused run passed 24 tests, including the plain text title test.
