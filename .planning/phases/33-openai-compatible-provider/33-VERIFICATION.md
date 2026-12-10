---
phase: 33-openai-compatible-provider
verified: "2026-12-10T17:15:25Z"
status: gaps_found
score: 3/4 roadmap criteria verified
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: []
  gaps_remaining: [large finite integer embeddings]
  regressions: []
gaps:
  - truth: EMB-001 large finite embedding direction
    status: failed
    reason: Identical finite components yield different outcomes depending on JSON number notation.
    artifacts:
      - path: src/mnv/providers.py
        issue: Integer tokens in embedding responses use the default JSON integer conversion.
    missing:
      - Accept the large finite integer encoding covered by the failing probe below and test it with the offline fake.
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/33-openai-compatible-provider/33-01-PLAN.md",".planning/phases/33-openai-compatible-provider/33-01-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-02-PLAN.md",".planning/phases/33-openai-compatible-provider/33-02-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-03-PLAN.md",".planning/phases/33-openai-compatible-provider/33-03-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-04-PLAN.md",".planning/phases/33-openai-compatible-provider/33-04-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-05-PLAN.md",".planning/phases/33-openai-compatible-provider/33-05-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-06-PLAN.md",".planning/phases/33-openai-compatible-provider/33-06-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-07-PLAN.md",".planning/phases/33-openai-compatible-provider/33-07-SUMMARY.md","README.md","pyproject.toml","src/mnv/cli.py","src/mnv/embeddings.py","src/mnv/eval.py","src/mnv/layers.py","src/mnv/mcp_embed_worker.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/semantic.py","src/mnv/store.py","tests/conftest.py","tests/test_cli_ingest.py","tests/test_cli_semantic.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_eval.py","tests/test_mcp_query.py","tests/test_mcp_retrieval.py","tests/test_openai_embeddings.py","tests/test_openai_json.py","tests/test_openai_provider.py","tests/test_store.py","uv.lock"]
covered_digest: "v4:sha256:c2ed63b167a5601508442aafe644e656e0b986d802b45de12b4075cae75434aa"
---

# Phase 33 verification

Re-verified OpenSpec task group 2 at `5b6c80d`. Three roadmap criteria passed. The EMB-001 encoding gap remains.

## Current submission

A fresh `HF_HUB_OFFLINE=1 uv run --offline --frozen python` probe used the two wire inputs in the “Failing offline probe” table below. It enabled the repository's socket and DNS guard and injected `ScriptedOpenAI` into the HTTP client. Each encoding reached the fake twice through the embedder factory and `embed_query`, once for dimension discovery and once for the query.

| Check | Result | Observed at `5b6c80d` |
| --- | --- | --- |
| Direction and unit length | Failed | The exponent response returned float32 [0.6, −0.8], norm 1.0. The integer response raised `ProviderError: embed embeddings: invalid response`. The assertion requiring two returned vectors exited 1. |
| Runtime parsing safeguard | Verified | The digit cap was 4,300 before and after both calls. A separate default `json.loads` call still rejected the 4,301-digit integer with `ValueError`. |
| Paired offline regression | Missing | The committed embedding tests still cover exponents and a 401-digit integer separately. `git diff --stat 805b5bf HEAD` lists only the phase verification report. |

Advisory findings and human checks for this round: none.

## Second corrective round

| Check | Result | Current evidence |
| --- | --- | --- |
| Equivalent wire encodings | Failed | A fresh `uv run --offline --frozen python` probe called the embedder factory and `embed_query` with the fake transport and IP/DNS guard enabled. The exponent row yielded float32 [0.6, −0.8], norm 1.0. The equivalent 4,301-digit integer row raised `ProviderError: embed embeddings: invalid response`. The comparison exited 1. The exact inputs are recorded below. |
| Process-wide parsing safeguard | Verified | The probe measured `sys.get_int_max_str_digits()` before and after both calls. Both measurements were 4300. |
| Checked-in offline regression for both encodings | Missing | The wire-exponent test checks −400, 400 and −324. The dominant-component test includes a 401-digit integer. Neither compares the two equivalent encodings beyond the runtime digit cap. |

`git diff --stat 805b5bf HEAD` shows only this verification report changed between the reviewed implementation and the submitted revision. The evidence below records the preceding corrective round on that same implementation.

### Suites rerun at `1f4f5df`

- `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q` — 980 passed, 4 deselected in 107.06 seconds.
- `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q -m model -rs` — 4 passed, 980 deselected in 6.30 seconds.
- `uv run --offline --frozen ruff check .` — all checks passed.

## Corrective round

| Check | Result | Evidence |
| --- | --- | --- |
| CFG-004 simultaneous searches | Verified | `test_simultaneous_searches_share_role_limit` aligned two independently created clients at the dimension probe. Both searches returned hits. Across two probes and two query requests, the fake measured one active request at peak. Each client holds the same role semaphore around its HTTP send. |
| CFG-006 maximum | Verified | The raw reply `1.0000000000000001` caused a second request naming the failed maximum. The corrected value 1 was returned. |
| CFG-006 multipleOf | Verified | The fake returned `0.07` on the first request. The result passed `multipleOf: 0.01` with exactly one request. The validator received decimal values for both the reply and the divisor. |
| EMB-001 small components | Verified | Negative wire exponents −324 and −400 retained direction [0.6, −0.8]. The separately parameterized scale tests checked float32 output against an independently computed unit vector. |
| EMB-001 large components | Failed | Ordinary large components and scientific notation passed. Two 4,301-digit integer components representing the same vector as the passing scientific-notation control failed during response decoding. |

### Failing offline probe

Using `uv run --offline --frozen python`, the probe enabled the socket guard from `tests/conftest.py`, injected its `ScriptedOpenAI` transport into the production HTTP client, and collected results from `get_embedder("openai", role=role).embed_query("billing")`. Each fresh client received a successful dimension probe [1, 0]. The second response had one row at index 0, with the following two components inserted as raw JSON numbers.

| Python expression for wire components | Expected float32 result | Observed |
| --- | --- | --- |
| `"3e4300,-4e4300"` | [0.6, −0.8] | [0.6, −0.8] |
| `"3" + "0"*4300 + ",-4" + "0"*4300` | [0.6, −0.8] | `ProviderError: embed embeddings: invalid response` |

The equality check exited 1. Both encodings carry the same finite numbers. In `OpenAIProvider._decode`, the embedding decoder uses Decimal for fractional and exponent tokens. Plain integer tokens reach Python's default JSON integer parser, whose default digit limit is 4,300. The failure precedes normalization. The 13 checked-in vector scale, exponent and dominant-component examples all passed.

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
| EMB-001 | 03–07 | Failed | The tested model selection, zero rows, dimension handling and retrieval paths passed. The failing offline probe above isolates a wire decoding gap for large finite inputs. |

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

Corrective verification commands ran from the worktree root.

- Focused `uv run --offline --frozen pytest -q` invocation selected the five new concurrency, numeric and vector regression functions plus `test_chat_network_is_blocked_in_test_and_child`. All 19 cases passed.
- `uv run --offline --frozen pytest -q` — 980 passed, 4 deselected in 115.53 seconds.
- `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q -m model -rs` — 4 passed, 980 deselected.
- `uv run --offline --frozen ruff check .` — all checks passed.

The initial verification at `4467c86` also recorded these runs:

- `uv run --offline --frozen pytest -q tests/test_openai_provider.py tests/test_openai_embeddings.py tests/test_openai_json.py tests/test_embeddings.py tests/test_config_docs.py` — 87 passed.
- `uv run --offline --frozen pytest -q tests/test_cli_ingest.py tests/test_store.py tests/test_eval.py tests/test_mcp_query.py tests/test_cli_semantic.py tests/test_mcp_retrieval.py tests/test_console_script.py -k "openai or remote or stored_width or stored_dimension or unknown_embedder"` — 26 passed, 135 deselected.
- `uv run --offline --frozen pytest -q tests/test_cli_ingest.py -k "installed_ingest_selects_embedder_offline or configured_ingest_selection"` — 8 passed, 49 deselected.

The phase plans contain no standalone shell probes or deferred human checks. The corrective source and test files had no unresolved debt markers. The phase has no CONTEXT.md decisions to check. The failing EMB-001 probe supplies direct evidence and requires no human verification.
