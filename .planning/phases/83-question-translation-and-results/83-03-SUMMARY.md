---
phase: 83-question-translation-and-results
plan: "03"
status: complete
completed: 2026-12-29
duration: 7min
subsystem: answers
tags: [translation, citations, enrichment]
requirements-completed: [TRN-004, TRN-008]
requires: ["83-01", "83-02"]
provides: [bilingual-citations, source-quote-validation]
affects: [ask, HTTP, enrichment]
tech-stack:
  added: []
  patterns: [request-scoped-question, separate-cited-streams]
key-files:
  created: [tests/test_question_answer.py, tests/test_bilingual_quotes.py]
  modified: [src/mnv/answer.py, src/mnv/cli.py, src/mnv/http_server.py, src/mnv/read_budget.py, src/mnv/role_contracts.py, src/mnv/enrich.py, src/mnv/enrich_store.py, src/mnv/enrich_items.py]
key-decisions: []
plan_head_before: f48168e1d4ef22f71871fa9656d8e387fec6230e
plan_head_after: 2a5e66d4fe7d2a77f6b0c413579b8e4c04eebff5
actuals:
  tokens: 8687
  tasks: 2
  commits: 12
---

# Answer and quote validation

The answer path uses one prepared question for retrieval, the prompt and public output. Quote checks compare the cited text streams separately. The cache identity includes original evidence.

## Checks

- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_answer.py tests/test_answer.py tests/test_cli_answer.py tests/test_http_answer.py` passed 52 tests.
- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_bilingual_quotes.py tests/test_enrich_cli.py` passed 9 tests.
- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_enrich_items.py tests/test_enrich_cache.py tests/test_enrich_publication.py tests/test_http_limits.py tests/test_http_audit.py -q --tb=short` passed 161 tests.
- Ruff passed on all owned files.

The first answer test found a missing prompt language. The first quote test dropped the Spanish quote. Both passed after the changes. All checks used synthetic data and offline providers.

## Task commits

- `4916d96` answers and citations.
- `2a5e66d` quote validation and cache identity.

The measured commit range includes concurrent work on other plans. The orchestrator owns shared milestone state.

## Deviations

The answer prompt lives in `role_contracts.py`. Its optional language argument preserves existing callers. The shared command policy travels with the HTTP deadline in `read_budget.py` so the translator gate can check actual store modes.

## Self-Check: PASSED

Both task commits are ancestors of the current head. Both test files exist.
