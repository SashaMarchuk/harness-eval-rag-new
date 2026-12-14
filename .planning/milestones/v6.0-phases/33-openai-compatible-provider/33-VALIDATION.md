---
phase: "33"
slug: openai-compatible-provider
status: draft
nyquist_compliant: true
wave_0_complete: false
created: "2026-12-10"
---

# Phase 33 validation

The phase goal is OpenSpec task group 2. Use the scenario headings below as pointers into the canonical delta specs. There is no phase CONTEXT.md. Execution records the observed red and green results in plan summaries.

| Wave / plan | Canonical scenarios or integration | Focused test modules under tests/ |
|---|---|---|
| 1 / 33-01 | CFG-004, “A chat call to a local fake server”, “A failed call does not leak the key”, “Rate limited” | test_openai_provider.py |
| 2 / 33-02 | CFG-006, “Fallback”, “An invalid reply is retried once” | test_openai_json.py |
| 2 / 33-03 | CFG-005, “Batches and no dimensions field”, “Prefixes”, “A long text”. EMB-001, “An OpenAI-compatible embedder” and existing hash and model2vec cases | test_openai_embeddings.py, test_embeddings.py, test_embeddings_model.py |
| 3 / 33-04 | EMB-001, “An unknown embedder”. Selection, changed and unchanged inputs, atomic publication and rollback | test_cli_ingest.py, test_store.py |
| 3 / 33-07 | Group 2 README examples for local multilingual and hosted services | test_config_docs.py |
| 4 / 33-05 | EMB-001 and CFG-005 retrieval compatibility at CLI semantic and eval entry points | test_cli_semantic.py, test_eval.py |
| 5 / 33-06 | EMB-001 and CFG-005 in MCP search, schema inspection and guarded SQL with a real embedding subprocess | test_mcp_retrieval.py, test_mcp_query.py, test_mcp_query_safety.py, test_mcp_query_safety_core.py |

## Feedback

At planning time all 14 task commands passed a read-only Bash syntax check. The three new provider test modules are created in plans 33-01 through 33-03. The other four plans add their assertions to existing modules. Their behavior results are collected during execution.

For CFG-004, capture the HTTPX request timeout extension on the first request and its retry with timeout_s set to 7. For EMB-001, separately assert that a blank input receives a local zero row without submission and that a nonblank input receiving an upstream all-zero vector raises a provider error.

Start each behavior test with a failing assertion against the normal API. A missing dependency or fixture setup error does not demonstrate a missing behavior. Run the automated command in each task after the fix. If a targeted check fails, repair that path and rerun before dependent plans. After each wave run `uv run --offline --frozen pytest` and `uv run --offline --frozen ruff check .` against the synced lock. Keep model-marked coverage in its existing cache-only lane.

## Fixture and failure evidence

33-01 supplies the first provider fixture and request-denial test. Use synthetic transcripts, temporary stores, deterministic replies and a disposable bearer marker. Deny IPv4 and IPv6 sockets, including loopback, and DNS resolution in pytest and spawned provider clients. Assert that representative loopback, external IP and DNS attempts fail in both processes. Route both profiles through a scripted HTTPX MockTransport, raise httpx.ReadTimeout for timeout cases, and exchange child scripts and observations through temporary files or pipes. Assert the requested path, model, auth presence, request order, wire payloads, returned values and captured errors at the boundary that the user invokes. Never copy authorization headers into summaries. Close clients and clean up child processes and files after each test.

## Source audit

The roadmap goal and task-group dependency are in 33-01, provider behavior in 33-01 through 33-03, embedding entry points in 33-04 through 33-06 and documentation in 33-07. The research responsibility map, transaction and privacy risks, dynamic binder and subprocess risks map to the corresponding integration plans above. The project test and portable-path checks run in the full suite. No phase decisions or deferred items were supplied in a CONTEXT.md.
