---
phase: 75-markdown-transcripts
fixed_at: 2026-12-27
review_path: .planning/phases/75-markdown-transcripts/75-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 75 (Markdown transcripts) review fixes

## Review after integration

Commit d74b246 (speech after Markdown headings) fixed CR-01 (lost first speaker). The reader now skips YAML comments when checking for speech between separators. Both new cases failed before the fix. All 30 Markdown tests passed afterward. The follow-up review found no open issues.

## Third iteration

WR-04 (lowercase speaker ambiguity) declined. A lowercase key with a scalar value is valid YAML even with blank lines on both sides. The proposed rule would turn a field such as `author: Alice` into a speaker when a blank line precedes the closing delimiter. The reader keeps the existing metadata precedence for these blocks. A lowercase speaker inside such a block can be lost.

## Second iteration

WR-03 (lost replies after YAML conversion) fixed in b6bd872 (spoken scalar values). The reader keeps scalar replies in speaker blocks and preserves lowercase keys and structured metadata. The regression test checks both speakers and line numbers for `yes` and `42`.

The ticket worktree passed all 28 offline Markdown tests, syntax checks and Ruff for both changed files.

## First iteration

The review in 1179a6c (blank-line parsing failures) identified two warnings. Both fixes changed `src/mnv/markdown.py` and `tests/test_ingest_markdown.py`.

- WR-01 (metadata after a blank line) fixed in b700e8f (metadata detection). The reader checks the first nonblank line. The tests cover author and tags.
- WR-02 (colon in speech) fixed in fae14b4 (speech between thematic breaks). The reader preserves the speaker block on YAML errors when explicit metadata is absent. Tests cover two speakers and invalid YAML with a title.

The ticket worktree passed syntax checks for both files. The focused offline Markdown suite passed 24 tests after the first fix and 26 after the second. Ruff passed for both files.

## Earlier review

Commit 4b2c6dd (Markdown parsing fixes) resolved three findings.

- CR-01 (heading with a colon) fixed. An equals underline takes precedence over speaker detection. The test checks the title and both speakers.
- CR-02 (structured metadata) fixed. A list-valued field stays out of the transcript. A block of strings matching speaker lines retains speaker precedence when both overrides are absent.
- CR-03 (prose between rules) fixed. The reader keeps both paragraphs when a blank follows the opening rule.

The follow-up review passed all 30 focused reader and command tests. No findings remain open.

## Previous review

Commit ecb2361 (Markdown text preservation) resolved both earlier findings.

- CR-01 (lost speaker) fixed. The reader keeps both speakers between standalone separators. The regression test checks lines 3 and 7.
- CR-02 (lost hashtag) fixed. Markdown now extracts headings once. The regression test checks both paragraphs and the fallback title.

The focused run passed 24 tests, including the plain text title test.
