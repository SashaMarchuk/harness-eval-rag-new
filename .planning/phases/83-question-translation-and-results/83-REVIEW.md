---
phase: 83-question-translation-and-results
reviewed: 2026-12-28T18:11:47Z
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
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 83 Code Review Report

## Summary

Reviewed the question preparation, retrieval, answer, quote, MCP and web paths and their offline tests. The second review found no open issues.

## Narrative Findings (AI reviewer)

The collection fix passed all seven offline web tests. The branch diff passed `git diff --check`.

## Resolved findings

### WR-01 — Duplicate meeting links opened the wrong transcript

The execution head discarded `hit.collection`. When two stores contained `team.srt`, both links pointed to `/meetings/team#t-1` and the handler returned the first matching meeting.

Commit `3edde85` binds multi-store URLs to the configured collection in `src/mnv/api.py:187,229` and `src/mnv/web.py:80,156,222`. The regression test in `tests/test_question_web.py:120` follows both links and checks each speaker, text and timestamp anchor. It also checks that an unknown collection returns 404. The existing single-store URL test still passes.
