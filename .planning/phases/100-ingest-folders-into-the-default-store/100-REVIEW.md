---
phase: 100-ingest-folders-into-the-default-store
reviewed: 2026-12-29T21:56:45Z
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
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

## Summary

Reviewed the phase changes and follow-up commits against STO-001, STO-002, STO-003, D2 and D3. Checked the README example, store selection, recursive discovery, transaction boundaries and repeat imports. The identity tests cover twelve combinations of path history, content and location. The seven-folder test checks stable IDs in reverse order.

## Withdrawn finding WR-01

The lead decided that a link and its target keep separate IDs. The parent directory resolves before the file name is appended. This preserves the discovery audits. The new test checks two meetings and two unchanged lines on repeat import. See the [disposition](100-REVIEW-FIX.md).

## Later changes

Commits 863c8652 and f5a716d6 came after this review. They were checked by the author with the tests and the CLI probe in [verification](100-VERIFICATION.md), not by a separate reviewer.
