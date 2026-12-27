---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T05:45:02Z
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
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 75 Markdown transcripts

## Summary

The review covered the Markdown reader, file selection and command tests through the latest execution commit. Two probes exposed errors in the handling of blank lines around YAML metadata and thematic breaks.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01 — A blank line turns metadata into a speaker

**File:** `src/mnv/markdown.py:26-42`

**Issue:** The reader discards a valid mapping whenever the opening delimiter precedes a blank line and both override keys are absent. With `---\n\nauthor: Alice\n---\nFirst point\n`, the result is one utterance by `author` saying `Alice First point`. Replacing the key with `tags: [work]` produces a speaker named `tags`.

**Fix:** Apply the existing mapping checks to the first nonblank line. Keep lowercase keys and structured values as metadata. Test both examples with and without the blank line.

### WR-02 — YAML parsing rejects a speaker between thematic breaks

**File:** `src/mnv/markdown.py:26-29,53-54`

**Issue:** The reader tries YAML before it can recognize a speaker block. The input `---\n\nAna: status: ok\n\n---\n\nBen: hi\n` raises `invalid Markdown front matter` because the second colon is invalid YAML. The existing thematic break test uses a simpler utterance that happens to parse as YAML.

**Fix:** Preserve the body when YAML parsing fails for a blank-delimited speaker block without explicit metadata. Test the two utterances and retain the invalid metadata tests.
