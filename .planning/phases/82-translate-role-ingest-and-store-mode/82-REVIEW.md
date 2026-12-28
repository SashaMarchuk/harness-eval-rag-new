---
phase: 82-translate-role-ingest-and-store-mode
reviewed: 2026-12-28T06:55:21Z
depth: standard
files_reviewed: 36
files_reviewed_list:
  - pyproject.toml
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/enrich.py
  - src/mnv/enrich_store.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/ingest.py
  - src/mnv/layers.py
  - src/mnv/local_translation.py
  - src/mnv/mcp_describe.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_search.py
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
  - tests/test_http_answer.py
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

## Second review cycle

Reviewed the follow-up changes to the local adapter, language counts, tests, README and audit. The language list contains 66 detector codes. The pinned card was unavailable offline. Three synthetic calls with a small Marian model and a fake tokenizer produced no generation warnings. The audit attributes the benchmark comparison to the lead.

### Resolved findings

- **Local ingest** (TRN-003). A synthetic 301-token input exceeded a 300-position encoder and raised IndexError. The adapter checks the token count before generation. The regression test checks the original text, failure count and next translation.
- **MCP search and get** (TRN-005). Selecting one collection from several bypassed the mode check. Search now checks the final selection. The regression test reproduced the mismatch and confirms both modes and the rebuild command. Shared HTTP search and get preserve the typed mismatch diagnostic. Other store errors keep their generic messages.

No open findings. The manifest and lock still require human review.

## HTTP answer follow-up

Resolved one warning in the HTTP answer handler (TRN-005). The handler opened a single store twice. It now assigns the mode after filtering and lets search validate the store before any provider call. The regression test runs the real answer path with a fake provider for both collection configurations. The response includes only the modes and rebuild hint.

No findings remain open. Human review of the dependency files remains pending.
