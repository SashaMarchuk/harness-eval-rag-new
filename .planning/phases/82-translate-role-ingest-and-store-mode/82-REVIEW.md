---
phase: 82-translate-role-ingest-and-store-mode
reviewed: 2026-12-28T05:13:47Z
depth: standard
files_reviewed: 33
files_reviewed_list:
  - pyproject.toml
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/enrich.py
  - src/mnv/enrich_store.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/ingest.py
  - src/mnv/layers.py
  - src/mnv/local_translation.py
  - src/mnv/mcp_describe.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_server.py
  - src/mnv/role_chat.py
  - src/mnv/semantic.py
  - src/mnv/show.py
  - src/mnv/store.py
  - src/mnv/translation.py
  - tests/test_cli_config.py
  - tests/test_cli_errors.py
  - tests/test_cli_ingest.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_eval_ci.py
  - tests/test_mcp_query.py
  - tests/test_sources_config.py
  - tests/test_store.py
  - tests/test_translation_choice.py
  - tests/test_translation_ingest.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 82 code review

Reviewed the phase diff, README, runtime pins and lock. Checked TRN-001, TRN-003, TRN-005 and TRN-007 against the ingest, build and reader paths. Compared the translation cache and recording keys with the provider configuration. Checked the original text, timing, keyword terms and failed meeting markers through layer construction.

## Fixed in the first review cycle

**Warning in src/mnv/store.py.** Replay blocked remote embedding roles but the local embedding loader could still fetch weights. The new test in tests/test_translation_ingest.py reproduced the issue with a fake loader. Replay now passes the cache-only flag to the loader. The README explains how to use the hash embedder instead.

## Follow-up review

The replay path checks the recording before constructing a translation client. A missing reply stops ingest. The new test confirms that the local embedding loader receives the cache-only flag. Normal ingest retains the existing download behavior. No findings remain open.

The operator approved Transformers 5.27.0 for the application extra. The benchmark keeps its measured versions and model pin. The Linux dry run selected the CPU wheel. Human review of the manifest and lock remains pending.
