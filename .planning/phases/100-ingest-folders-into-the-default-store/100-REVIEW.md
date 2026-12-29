---
phase: 100-ingest-folders-into-the-default-store
reviewed: 2026-12-29T20:45:33.102Z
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
  necessity: 0
status: issues_found
---

## Summary

Reviewed the phase changes against STO-001, STO-003 and design decisions D2 and D3.

## Warnings

### WR-01 Edited transcripts duplicate legacy meetings

**File** src/mnv/store.py:565-574

A format 2 store created before this change has no source fingerprint. The digest check rejects an edited file even when the original filename matches. The importer keeps stale rows and creates a second meeting.

Use the stored filename for a matching top-level source and retain the digest check for nested files. Add a regression test for the first edit after upgrading.
