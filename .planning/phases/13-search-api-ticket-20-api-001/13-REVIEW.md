---
phase: 13-search-api-ticket-20-api-001
reviewed: 2026-12-06T03:09:11Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - pyproject.toml
  - src/mnv/api.py
  - src/mnv/index.py
  - src/mnv/search.py
  - tests/test_api.py
  - tests/test_console_script.py
  - tests/test_index.py
  - tests/test_search.py
  - uv.lock
findings:
  critical: 2
  warning: 0
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 13 Code Review Report

## Summary

Reviewed the Search API, index format changes, search ranking and result limits, regression tests, and dependency declarations. GSD resolved the file scope from the phase range because it could not parse the task commit tables. API-001's successful search and client validation paths are covered. The findings concern the required HTTP 503 response for a damaged index.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Malformed index data can return HTTP 200 and an incorrect result

**Severity:** BLOCKER

**File:** `src/mnv/api.py:54`, `src/mnv/search.py:64`

**Issue:** The route checks the version and waits for ranking or formatting to raise. Many structural errors do not raise. A posting with a negative chunk position uses Python's indexing from the end and can select a different chunk. A non-text title or speaker can reach the caller in a successful response. Invalid chunk or posting data that the current query does not visit can instead yield HTTP 200 with an empty list. The index version is a format identifier and supplies no integrity check.

**Fix:** Validate the saved v2 index at the API read boundary before ranking. Check container and row types, meeting and chunk references, nonnegative integer times, numeric statistics, and posting indices and frequencies. Map expected validation failures to the existing fixed HTTP 503 message. Keep the CLI's existing loader contract and add API regression coverage that includes a query which does not match the broken entry.

### CR-02: Some damaged indexes still yield HTTP 500

**Severity:** BLOCKER

**File:** `src/mnv/api.py:53`, `src/mnv/api.py:70`, `src/mnv/search.py:40`, `src/mnv/search.py:87`

**Issue:** The error handler misses `RecursionError` from decoding overly nested JSON and `OverflowError` from converting a non-finite saved timestamp to an integer. Result construction also falls outside the guarded block. A malformed chunk meeting ID containing a list can raise `TypeError` in the title lookup after the handler, while invalid Unicode scalar strings can fail during response encoding. Each path bypasses the required fixed HTTP 503 response.

**Fix:** Translate expected JSON decode failures and validate numeric and UTF-8 string fields before ranking and response encoding. Keep result construction within the damaged-index boundary and add regression cases for decoder and field failures.
