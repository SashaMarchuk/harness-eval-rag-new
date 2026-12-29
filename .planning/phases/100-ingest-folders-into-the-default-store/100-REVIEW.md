---
phase: 100-ingest-folders-into-the-default-store
reviewed: 2026-12-29T21:38:37Z
depth: standard
files_reviewed: 29
files_reviewed_list:
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/find.py
  - src/mnv/ingest.py
  - src/mnv/store.py
  - tests/conftest.py
  - tests/test_bilingual_results.py
  - tests/test_cli_answer.py
  - tests/test_cli_config.py
  - tests/test_cli_doctor.py
  - tests/test_cli_errors.py
  - tests/test_cli_find.py
  - tests/test_cli_index.py
  - tests/test_cli_ingest.py
  - tests/test_cli_search.py
  - tests/test_cli_semantic.py
  - tests/test_cli_serve.py
  - tests/test_cli_show.py
  - tests/test_console_script.py
  - tests/test_eval.py
  - tests/test_eval_replay.py
  - tests/test_mcp_query.py
  - tests/test_mcp_server.py
  - tests/test_question_translation.py
  - tests/test_retrieval_eval.py
  - tests/test_sources_config.py
  - tests/test_store.py
  - tests/test_store_selection.py
  - tests/test_translation_ingest.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 1
status: issues_found
---

## Summary

Reviewed the phase diff and the follow-up changes against STO-001, STO-002, STO-003 and decisions D2 and D3. The legacy-row decision supersedes the earlier review of WR-01. The twelve identity cases cover repeat imports. The seven-folder test checks stable IDs in reverse order. Store selection tests use a temporary MNV_HOME.

## WR-01 File links conflict with resolved path identity

In src/mnv/store.py, _batch_sources resolves the parent only. A link and its target get separate IDs. Resolving the full path and processing it once fixes the duplicate but breaks both discovery audits in tests/test_path_local.py. See the [fix report](100-REVIEW-FIX.md). A decision on file links is pending.
