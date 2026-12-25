---
phase: 56-judged-evals-and-replay
reviewed: 2026-12-25T21:28:32Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - README.md
  - src/mnv/answer.py
  - src/mnv/answer_eval.py
  - src/mnv/cli.py
  - src/mnv/extraction_eval.py
  - src/mnv/provider_json.py
  - src/mnv/retrieval_eval.py
  - src/mnv/role_chat.py
  - src/mnv/summary_eval.py
  - tests/eval/answer-gold.jsonl
  - tests/eval/extraction-gold.jsonl
  - tests/eval/replay/replies.jsonl
  - tests/eval/summary-gold.jsonl
  - tests/test_eval_answer.py
  - tests/test_eval_ci.py
  - tests/test_eval_extraction.py
  - tests/test_eval_replay.py
  - tests/test_eval_summary.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 56 Code Review

## Summary

The second review covered all 18 files. The five original regression cases now pass. A malformed reply can still bypass credential screening.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-02: A malformed escape skips credential checks on later strings

**File:** src/mnv/role_chat.py:36-49,81-102,169-172

**Issue:** The scanner stops at the first invalid escape. With the synthetic credential `synthetic` and reply `{"bad":"\q","value":"\u0073ynthetic"}`, the guard returns false. The cache writes the reply before validation. The retry in src/mnv/provider_json.py:160-173 leaves that first record on disk even if correction succeeds.

**Fix:** Fail closed when the scanner cannot inspect a string in a reply with configured credentials. Add an offline regression for a malformed first string followed by an escaped credential. Verify the writer leaves the cache untouched.

## Resolved findings

- CR-01 (escaped credentials in valid JSON) now checks each key and value before duplicates collapse. The tests include duplicate keys and embedded quotes.
- WR-01 (gold Unicode) now rejects a lone surrogate on its original line and accepts a valid pair.
- WR-02 (replay Unicode) now checks UTF-8 before appending. The test reopens the cache after rejection.
- WR-03 (answer dry runs) now counts both stores and the reference judgment.
- WR-04 (summary dry runs) now counts the remote probe and only submitted queries.
