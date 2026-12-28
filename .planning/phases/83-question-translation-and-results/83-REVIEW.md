---
phase: 83-question-translation-and-results
reviewed: 2026-12-28T18:11:19Z
depth: standard
files_reviewed: 25
files_reviewed_list:
  - src/mnv/answer.py
  - src/mnv/api.py
  - src/mnv/cli.py
  - src/mnv/enrich.py
  - src/mnv/enrich_items.py
  - src/mnv/enrich_store.py
  - src/mnv/evidence.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_search.py
  - src/mnv/read_budget.py
  - src/mnv/role_contracts.py
  - src/mnv/semantic.py
  - src/mnv/translation.py
  - src/mnv/web.py
  - tests/test_bilingual_quotes.py
  - tests/test_bilingual_results.py
  - tests/test_config_docs.py
  - tests/test_http_audit.py
  - tests/test_http_limits.py
  - tests/test_question_answer.py
  - tests/test_question_mcp.py
  - tests/test_question_translation.py
  - tests/test_question_web.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 83 Code Review Report

## Summary

Reviewed the question preparation, retrieval, answer, quote, MCP and web paths and their offline tests. The web page loses the collection identity of each hit.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: BLOCKER — Duplicate meeting links open the wrong transcript

**File:** `src/mnv/api.py:184-196,223-234`, `src/mnv/web.py:154,217-219`

**Issue:** The search projection discards `hit.collection`. Two collections can both contain `team.srt` at second one. Both links point to `/meetings/team#t-1` and the handler returns the first matching meeting. The second link highlights the first collection's row. The mixed-store test uses different meeting IDs and misses this WEB-003 failure.

**Fix:** Preserve the collection in multi-store results. Encode it in the link before the fragment and restrict lookup to the matching configured store reference. Preserve existing single-store URLs. Add an offline test that follows both links and verifies the speaker and text at each destination.
