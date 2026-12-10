---
phase: 33-openai-compatible-provider
verified: "2026-12-10T16:30:29Z"
status: passed
score: 4/4 roadmap criteria verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/33-openai-compatible-provider/33-01-PLAN.md",".planning/phases/33-openai-compatible-provider/33-01-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-02-PLAN.md",".planning/phases/33-openai-compatible-provider/33-02-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-03-PLAN.md",".planning/phases/33-openai-compatible-provider/33-03-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-04-PLAN.md",".planning/phases/33-openai-compatible-provider/33-04-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-05-PLAN.md",".planning/phases/33-openai-compatible-provider/33-05-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-06-PLAN.md",".planning/phases/33-openai-compatible-provider/33-06-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-07-PLAN.md",".planning/phases/33-openai-compatible-provider/33-07-SUMMARY.md","README.md","pyproject.toml","src/mnv/cli.py","src/mnv/embeddings.py","src/mnv/eval.py","src/mnv/layers.py","src/mnv/mcp_embed_worker.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/semantic.py","src/mnv/store.py","tests/conftest.py","tests/test_cli_ingest.py","tests/test_cli_semantic.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_eval.py","tests/test_mcp_query.py","tests/test_mcp_retrieval.py","tests/test_openai_embeddings.py","tests/test_openai_json.py","tests/test_openai_provider.py","tests/test_store.py","uv.lock"]
covered_digest: "v4:sha256:e2d26e0fa62b8a2278d970b528c33dfe1b83e4df4395dd65350a62071763ce24"
---

# Phase 33 verification

Verified OpenSpec task group 2 on the ticket branch at `4467c86`. This is the initial verification. Both ticket acceptance checks passed.

## Acceptance evidence

| Check | Result | Observed evidence |
| --- | --- | --- |
| Embeddings and JSON replies on local and hosted compatible servers | Verified | The local Ollama and hosted README examples loaded through the config parser. Each exercised the real client with an in-process HTTP server double. The tests checked the paths, configured models, optional authorization, embedding results and parsed JSON. |
| Fake server and offline execution | Verified | `openai_transport` requires `offline_network` and routes requests to `httpx.MockTransport`. The fixture rejects IP sockets and DNS and installs the same guard for Python children. `test_chat_network_is_blocked_in_test_and_child` passed. No live endpoint or weights download was needed. |

## Roadmap and plan verification

Canonical source files are under `openspec/changes/add-providers-and-readers/specs/`. All four IDs from the roadmap appear in the plans and requirements index.

| Roadmap ID | Plans | Result | Runtime evidence |
| --- | --- | --- | --- |
| CFG-004 | 01, 07 | Verified | Configured chat requests returned the fake service's reply. Tests exercised a 401 with diagnostic redaction, 429 with Retry-After, timeout, 5xx, retry exhaustion and the concurrency bound. |
| CFG-005 | 03, 04, 07 | Verified | The fake recorded a dimension probe and batches of 32, 32 and 6. Tests checked the submitted prefixes, optional dimensions, truncation count, request order and normalized output. Ingest exposed the cut count. |
| CFG-006 | 02, 07 | Verified | Structured replies passed schema and role checks. A 400 selected the next format and subsequent clients reused it. Invalid items received one correction, and later items succeeded after an exhausted correction. |
| EMB-001 | 03–07 | Verified | The factory produced unit float32 vectors at the probed width and zero rows for blanks. CLI selection, invalid option handling, the pinned local loader and deterministic hash behavior passed. Remote ingest, retrieval and evaluation used the configured model and stored dimension. |

## Artifacts, wiring and data flow

GSD artifact checks passed for all seven plans. Its key-link matcher recognized the README reference but missed Python imports and indirect calls. The following call paths and behavioral tests establish those links.

| Plan | Production path | Behavioral evidence |
| --- | --- | --- |
| 01 | RoleConfig → OpenAIProvider → HTTPX client → assistant content | Local and hosted transport tests inspected the configured request and checked the returned text. |
| 02 | chat_json → OpenAIProvider.chat → response content → validator | The fake supplied each response. Tests counted requests and checked the final JSON or item error. |
| 03 | Embedder factory → OpenAIEmbedder → embeddings POST → index-ordered array | Fake responses included reordered rows, varying dimensions and malformed vectors. |
| 04 | CLI ingest → store → layers → document embedding → DuckDB | Store tests checked unchanged data, incompatible updates and publication state after a later provider failure. |
| 05 | Semantic CLI and evaluation → stored backend → embed_query → ranking | Tests checked a cited hit and the inputs submitted for evaluation questions. |
| 06 | MCP search and guarded SQL → stored backend or lazy worker → embed_query | The stdio test observed a 1024-wide SQL vector and cosine score of 1.0. Metadata and ordinary SQL generated zero requests. Timeout cleanup and recovery passed. |
| 07 | README examples → configuration loader → provider clients | Both documented configurations produced the expected wire requests. |

## Commands and results

All commands ran from the worktree root.

- `uv run --offline --frozen pytest -q tests/test_openai_provider.py tests/test_openai_embeddings.py tests/test_openai_json.py tests/test_embeddings.py tests/test_config_docs.py` — 87 passed.
- `uv run --offline --frozen pytest -q tests/test_cli_ingest.py tests/test_store.py tests/test_eval.py tests/test_mcp_query.py tests/test_cli_semantic.py tests/test_mcp_retrieval.py tests/test_console_script.py -k "openai or remote or stored_width or stored_dimension or unknown_embedder"` — 26 passed, 135 deselected.
- `uv run --offline --frozen pytest -q tests/test_cli_ingest.py -k "installed_ingest_selects_embedder_offline or configured_ingest_selection"` — 8 passed, 49 deselected.

The phase plans contain no standalone shell probes or deferred human checks. The changed source and test files had no unresolved debt markers. No acceptance gaps or manual verification items were found.
