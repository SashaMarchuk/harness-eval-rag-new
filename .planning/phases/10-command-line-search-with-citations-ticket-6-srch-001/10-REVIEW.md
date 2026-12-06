---
phase: 10-command-line-search-with-citations-ticket-6-srch-001
reviewed: 2026-12-06T00:47:31Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - src/mnv/cli.py
  - src/mnv/search.py
  - tests/test_cli_search.py
  - tests/test_console_script.py
  - tests/test_search.py
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
  necessity: 0
status: issues_found
---

# Phase 10 Code Review Report

## Summary

Reviewed the CLI dispatch, index reader, BM25 ranking, citation rendering, and their tests against the search spec and the index writer. The ranking can change on a valid index when equivalent queries present the same terms in a different order.

## Narrative Findings

### WR-01 Query word order can reverse tied results

**File** `src/mnv/search.py:67`

Adding each floating-point contribution to the running total makes rounding depend on query word order. Two equal-length chunks containing `alpha beta gamma gamma` and `alpha alpha beta gamma` swap positions between `alpha beta gamma` and `gamma beta alpha`, although both have the same three BM25 contributions. Sum the contributions with `math.fsum` before ranking and test both query orders.

### IN-01 A foreign index can pass JSON parsing and fail during search

**File** `src/mnv/search.py:52`

A parseable file with missing fields can raise a traceback during ranking. Format and shape validation would give the user a rebuild diagnostic.

### IN-02 Citation fields can contain terminal control characters

**File** `src/mnv/search.py:104`

The formatter prints meeting ids, speaker names, and snippets from local transcript data. Control-character replacement at the output boundary would preserve the displayed citation layout.
