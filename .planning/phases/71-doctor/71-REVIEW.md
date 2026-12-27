---
phase: 71-doctor
reviewed: 2026-12-27T03:07:21Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/mnv/doctor.py
  - src/mnv/cli.py
  - tests/test_cli_doctor.py
  - README.md
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 71 Doctor code review

## Summary

The review covered the Doctor command, shared CLI changes, tests and documentation for ONB-002. Two local reproductions exposed incorrect provider results and unsafe terminal output.

The follow-up review confirmed both fixes. No findings remain open.

## Resolved findings

### CR-01 Fixed — Invalid embedding responses passed the probe

**File:** `src/mnv/doctor.py:122-124`

**Issue:** A mocked response of `{"data":[{}]}` returns `ok` for the embed provider. The probe also omits the configured dimensions. The regular provider sends the requested dimensions and checks the returned vector in `src/mnv/openai_embeddings.py:83-105`.

**Fix:** Doctor closes the existing embedder after its single dimension probe. The constructor closes the client on failure. Both regression cases verify the request count and dimensions.

### CR-02 Fixed — Configuration paths could inject terminal commands

**File:** `src/mnv/doctor.py:35-44`, `src/mnv/doctor.py:61`

**Issue:** A missing data directory named `bad\x1b[2J` produces a fix containing the raw screen-clear sequence. The configuration accepts this path and splitting lines leaves the escape intact. Store paths and unknown keys also reach this renderer.

**Fix:** The shared diagnostic formatter replaces control characters before final redaction. The path regression test confirms the output contains no escape character.
