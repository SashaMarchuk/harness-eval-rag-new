---
phase: 54-ticket-143-answer-mode-and-cited-responses
reviewed: 2026-12-25T15:43:27Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - src/mnv/answer.py
  - src/mnv/audit.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/http_server.py
  - src/mnv/role_contracts.py
  - tests/test_answer.py
  - tests/test_cli_answer.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_http_access.py
  - tests/test_http_answer.py
  - tests/test_http_audit.py
  - tests/test_http_policy.py
findings:
  critical: 2
  warning: 1
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 54 Code Review

**Reviewed:** 2026-12-25T15:43:27Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

The review traced both entry points through retrieval, provider calls, citations and output. The phase resolver used the commit range because task commit rows were missing. The Python file list matched the ticket branch diff.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01 — BLOCKER — Claim formatting changes ordinary whitespace

**File:** `src/mnv/cli.py:654`

**Issue:** The text renderer passes claims through `_field`, which replaces tabs and newlines with spaces. A two-line claim loses its line break. This affects ANS-002.

**Fix:** Preserve tabs and newlines in claim output while protecting terminals from escape sequences. Test a multiline recorded claim in both formats.

### CR-02 — BLOCKER — Invalid Unicode crashes the CLI

**File:** `src/mnv/role_contracts.py:79`

**Issue:** The JSON decoder accepts an escaped lone surrogate as a string. The schema accepts it too. A claim containing this value causes a UnicodeEncodeError in CLI output at `src/mnv/cli.py:643` or `src/mnv/cli.py:654`. HTTP serialization fails at `src/mnv/http_server.py:61`.

**Fix:** Pass a check to `chat_role_json` that rejects claim text containing lone surrogates. Exercise the existing correction and provider error paths with a recorded reply.

## Warnings

### WR-01 — WARNING — New provider calls can start after timeout

**File:** `src/mnv/answer.py:27,68,79`

**Issue:** The timeout at `src/mnv/http_server.py:58` cancels the await but leaves the worker thread running. The command provider uses its own timeout. A slow first ranking call can finish after HTTP 504 and the worker can still start more ranking, answer and support calls.

**Fix:** Check the active read budget before each role call. Test cancellation during the first ranking call and assert that no further calls start.
