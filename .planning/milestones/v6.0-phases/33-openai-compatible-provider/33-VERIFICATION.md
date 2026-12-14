---
phase: 33-openai-compatible-provider
verified: "2026-12-10T18:26:33Z"
status: passed
score: 4/4 roadmap criteria verified
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: [shared embed role concurrency across MCP tools]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/33-openai-compatible-provider/33-01-PLAN.md",".planning/phases/33-openai-compatible-provider/33-01-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-02-PLAN.md",".planning/phases/33-openai-compatible-provider/33-02-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-03-PLAN.md",".planning/phases/33-openai-compatible-provider/33-03-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-04-PLAN.md",".planning/phases/33-openai-compatible-provider/33-04-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-05-PLAN.md",".planning/phases/33-openai-compatible-provider/33-05-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-06-PLAN.md",".planning/phases/33-openai-compatible-provider/33-06-SUMMARY.md",".planning/phases/33-openai-compatible-provider/33-07-PLAN.md",".planning/phases/33-openai-compatible-provider/33-07-SUMMARY.md","README.md","pyproject.toml","src/mnv/cli.py","src/mnv/embeddings.py","src/mnv/eval.py","src/mnv/layers.py","src/mnv/mcp_embed_worker.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/semantic.py","src/mnv/store.py","tests/conftest.py","tests/test_cli_ingest.py","tests/test_cli_semantic.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_eval.py","tests/test_mcp_query.py","tests/test_mcp_retrieval.py","tests/test_openai_embeddings.py","tests/test_openai_json.py","tests/test_openai_provider.py","tests/test_store.py","uv.lock"]
covered_digest: "v4:sha256:5d21fe55c5f20e061d4230e3bfa924a5012f098a8317194ebd6a54fdb2e26360"
---

# Phase 33 verification

All four roadmap criteria passed at `7a9d7b5`. This round verified the CFG-004 changes in `8cc5fbe`.

## CFG-004 shared concurrency on one MCP server

| Acceptance check | Observed evidence |
| --- | --- |
| Concurrent public tools complete | One stdio MCP client launched `run_query`, then called `semantic_search` while the SQL worker was handling its dimension probe. Both returned the expected utterance ID `synthetic#u0001`. |
| One active request across both tools, including probes | With `max_concurrency=1`, the fake recorded four request intervals from two process IDs, including two dimension probes. Every interval ended before the next one began. A second run measured a peak of one active request, with probe durations of 504 ms and 502 ms. |
| Query-worker isolation | The SQL path acquires the same parent-process role semaphore used by the semantic provider before launching its serial embedding child. ExitStack cleanup reaps the child before releasing its slot. A separate timeout test confirmed that the stalled worker PID disappeared and subsequent SQL and embedding calls succeeded. |
| Offline execution | `remote_mcp_store` installs the fake HTTP transport and an audit hook that denies network access for the server and worker. The MCP client communicates over stdio. |

### Current verification commands

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q tests/test_mcp_query.py::test_public_search_tools_share_embed_slots` | 1 passed in 2.58 seconds |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q tests/test_mcp_query.py::test_remote_guarded_query_kills_stalled_provider_worker` | 1 passed in 2.91 seconds |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q` | 988 passed, 4 deselected in 159.17 seconds |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q -m model -rs` | 4 passed, 988 deselected |
| `uv run --offline --frozen ruff check .` | All checks passed |

## CFG-006 caller-visible results

| Offline provider test | Observed result |
| --- | --- |
| `test_role_checks_exact_probability` | The schema admitted the first number. The role rejected `1.0000000000000001`, the second request named the role-check failure, and the caller received the corrected probability 0.5. |
| `test_returned_number_satisfies_exclusive_minimum` | One request returned exactly `Decimal("1.0000000000000001")` to the caller, above the exclusive minimum of 1. |
| `test_equivalent_large_integers_pass_on_first_reply` | With an integer schema and minimum zero, separate responses containing `1e309` and its 310-digit integer spelling each produced exactly `10**309` in one request. |

These tests invoke `chat_json` with a real configured `OpenAIProvider`. Its chat transport reads the fake HTTP response, and `_validate` parses the content once. Fractional values retain decimal precision and integral values become Python integers. The schema, role callback and caller all receive that parsed result. The fixture installs the socket and DNS guard before constructing the fake transport.

A separate in-memory HTTP probe returned the top-level number `1.0000000000000001` with an exclusive minimum of 1 and a role callback that also required a value above 1. After one request to `/v1/chat/completions`, the caller received the identical object recorded by the callback. It compared equal to `Decimal("1.0000000000000001")`. The probe denied socket operations throughout.

## EMB-001 corrective verification

| Check | Observed evidence |
| --- | --- |
| Equivalent finite inputs | `test_long_integer_and_exponent_vectors_match` supplied raw HTTP response bytes through the fake provider. One query returned two plain 4,301-digit integers starting with 3 and −4, each followed by 4,300 zeroes. The next returned `3e4300,-4e4300`. Both float32 rows matched [0.6, −0.8], had norm 1 within the test tolerance and compared exactly equal to one another. |
| Production data flow | `get_embedder("openai", role=...)` created the backend and made its dimension probe. Each `embed_query` passed the fake HTTP response through `OpenAIProvider._decode`. The embedding decoder reads long integer tokens directly into Decimal. `OpenAIEmbedder._normalize` scales by the largest absolute component before computing the unit vector and casting to float32. |
| Process-wide safeguards | An in-process probe ran the regression between two calls to the standard JSON decoder. Before and after, the interpreter's digit cap was 4,300 and `json.loads` rejected the plain 4,301-digit component. A second process repeated the check with `PYTHONINTMAXSTRDIGITS=640`, with the same result at that cap. |
| Offline transport | The regression uses `openai_transport` from `tests/conftest.py`. It injects `httpx.MockTransport` into the HTTP client and activates the IP socket and DNS guard. `test_chat_network_is_blocked_in_test_and_child` also passed. |

## Roadmap criteria

Canonical scenarios are in the [provider spec](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md) and [embedding spec](../../../openspec/changes/add-providers-and-readers/specs/embeddings/spec.md).

| Criterion | Plans | Result and evidence |
| --- | --- | --- |
| CFG-004 | 01, 07 | Verified. Local Ollama and hosted configuration examples exercised the configured endpoints, model names and optional authorization using the fake. Chat tests covered retries, timeout, Retry-After and redacted failures. Two concurrent searches returned hits and generated four requests, including both dimension probes. The fake measured one active request at peak with a role limit of one. |
| CFG-005 | 03, 04, 07 | Verified. The fake received a dimension probe and batches of 32, 32 and 6. Tests checked optional dimensions, prefixes, order, word-boundary cuts and the count reported for truncated inputs. |
| CFG-006 | 02, 07 | Verified. Local and hosted examples returned the expected JSON. Tests checked HTTP 400 format fallback, reuse of the successful mode and one correction per invalid item. The wire value `1.0000000000000001` with maximum 1 caused two requests and the second prompt identified the maximum error. The value `0.07` with `multipleOf: 0.01` succeeded in one request. |
| EMB-001 | 03–07 | Verified. Fake-backed factory tests checked the provider name, probed dimension, empty inputs and normalized rows. Small and large scales, including negative exponents beyond float64 range, preserved direction. The paired wire-encoding test above closes the previous gap. Existing ingest, store, query and model tests also passed. |

## Previous corrective-round commands

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q tests/test_openai_json.py tests/test_openai_embeddings.py tests/test_openai_provider.py tests/test_config_docs.py::test_local_ollama_readme_example tests/test_config_docs.py::test_hosted_openai_readme_example tests/test_store.py::test_simultaneous_searches_share_role_limit` | 95 passed in 1.77 seconds |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen python` with the digit-cap checks around `pytest.main(["-q", "tests/test_openai_embeddings.py::test_long_integer_and_exponent_vectors_match"])` | 1 passed. Standard decoder rejected the long integer before and after. |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q` | 987 passed, 4 deselected in 116.97 seconds |
| `HF_HUB_OFFLINE=1 uv run --offline --frozen pytest -q -m model -rs` | 4 passed, 987 deselected |
| `uv run --offline --frozen ruff check .` | All checks passed |

## Test quality and advisory findings

The CFG-006 tests independently assert expected values and request counts. The embedding regression uses the 3-4-5 triangle as its direction oracle, checks dtype and length, and compares both returned arrays. All 30 declared plan artifact entries passed the GSD checker. Its literal-path link scan recognized the README link but missed Python imports. Source inspection and behavioral tests confirmed the provider, embedding, ingest, search and MCP call paths. The changed source and tests contain no unresolved debt markers. The phase declares no standalone shell probe or deferred human check.

Decision coverage was inapplicable because the phase has no CONTEXT.md. No advisory findings or human verification items remain.
