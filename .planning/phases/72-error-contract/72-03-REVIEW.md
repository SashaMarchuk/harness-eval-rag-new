---
phase: 72-error-contract
reviewed: 2026-12-27T17:32:46Z
depth: standard
files_reviewed: 60
files_reviewed_list:
  - src/mnv/admin_cli.py
  - src/mnv/build.py
  - src/mnv/catalog.py
  - src/mnv/catalog_keys.py
  - src/mnv/cli.py
  - src/mnv/command_provider.py
  - src/mnv/config.py
  - src/mnv/diagnostics.py
  - src/mnv/docx_text.py
  - src/mnv/embeddings.py
  - src/mnv/enrich.py
  - src/mnv/enrich_store.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/gdrive.py
  - src/mnv/help_cli.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/markdown.py
  - src/mnv/mcp_config.py
  - src/mnv/mcp_server.py
  - src/mnv/openai_embeddings.py
  - src/mnv/provider_json.py
  - src/mnv/providers.py
  - src/mnv/retrieval_eval.py
  - src/mnv/review.py
  - src/mnv/role_chat.py
  - src/mnv/routing.py
  - src/mnv/search.py
  - src/mnv/semantic.py
  - src/mnv/show.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/summary_eval.py
  - src/mnv/upload.py
  - tests/test_build_concurrency.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_add.py
  - tests/test_cli_batches.py
  - tests/test_cli_config.py
  - tests/test_cli_errors.py
  - tests/test_cli_find.py
  - tests/test_cli_index.py
  - tests/test_cli_ingest.py
  - tests/test_cli_route_review.py
  - tests/test_cli_search.py
  - tests/test_cli_semantic.py
  - tests/test_cli_serve.py
  - tests/test_cli_show.py
  - tests/test_cli_sync.py
  - tests/test_collections_config.py
  - tests/test_console_script.py
  - tests/test_duplicates.py
  - tests/test_enrich_publication.py
  - tests/test_eval.py
  - tests/test_gdrive.py
  - tests/test_retrieval_compare.py
  - tests/test_routing.py
  - tests/test_sources_config.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 72 code review

## Summary

I reviewed the execution diff from the phase plan through the execution summary. I traced Drive setup and download failures, provider and reader wrappers, configuration labels and debug output against ONB-003 and CFG-003. The Drive setup path retains the diagnostic through the exception argument. The download path treats the external reason as a field. I found two gaps in the collision tests.

## Resolved findings

The first automatic re-review found no open issues. All 28 focused cases passed.

The configuration check also reproduced a collision in the fixed label `models.summarize` in both modes. The fix preserves that label and still masks a credential that spans the separator and the unknown key. The matrix now exercises both store rebuild commands and a nested provider validation reason.

### WR-01: The trace assertion accepts a credential as an exception name

**File:** `tests/test_cli_errors.py:799-800`

**Issue:** The regex accepts any word as the exception name. I called the helper with a traceback header, a line containing only the synthetic credential, and the expected error line. The assertion passed. This can hide a regression in the external exception name handling in `src/mnv/cli.py:187-191`.

**Fixed:** The trace assertion now checks matching names against known exception classes. The synthetic leak probe fails the assertion. External classes with short and long matching names produce the expected marker.

### WR-02: The collision matrix substitutes the wrong provider operation

**File:** `tests/test_cli_errors.py:961-969`

**Issue:** The execution commit builds every OpenAI error with the classify role and chat operation. The embedding errors in `src/mnv/openai_embeddings.py:90-114` use the embed role and embeddings operation. The test can pass when the actual operation label disappears.

**Fixed:** The embedding cases use the embed role and embeddings operation. The test checks the literal prefix `embed embeddings:`.

---

_Reviewer: GSD code reviewer_
