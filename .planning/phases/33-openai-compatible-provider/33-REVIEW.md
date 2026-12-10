---
phase: 33
depth: standard
status: resolved
---

# Phase 33 code review

Reviewed the seven phase plans' implementation at 80f284b, including the provider transport, structured replies, embeddings, storage, CLI and MCP callers, offline fixtures and README examples.

| ID | Severity | Finding |
| --- | --- | --- |
| WR-01 | Warning | In `provider_json._request`, the json_object fallback drops the caller's schema. A server that only supports object mode receives no field names, types or required properties unless the caller duplicated them in its messages. Include the current schema in the instructions on every object-mode call. |
| WR-02 | Warning | In `OpenAIEmbedder._embed`, a single word longer than the budget can truncate to an empty string and still reach the embeddings endpoint. Providers that reject empty inputs then fail the whole batch. Restore the zero row locally after truncation and retain the cut count. |

Both findings are fixed. See [fixes and regression results](33-REVIEW-FIX.md).

## Corrective round at 4350ef7

Reviewed the shared role semaphore, the search and dimension-probe request paths, numeric JSON Schema validation, embedding normalization, and the offline regression tests.

| ID | Severity | Finding | Resolution |
| --- | --- | --- | --- |
| WR-03 | Warning | Embedding responses passed through binary64 JSON decoding before scaling. The wire vector `[3e-324, -4e-324]` lost its 3:4 ratio. At exponents −400 and 400 the same direction was rejected as zero or nonfinite. | Fixed. The embeddings endpoint decodes decimal components directly and the embedder scales them before converting the ratios to binary floats. All three fake-provider cases failed before the fix and passed afterward. |

Re-review traced request limiting through both probe and query calls, and checked the exact-number validation path for bounds and decimal multiples. All findings are resolved.

## EMB-001 corrective round at b20191e

Reviewed the embedding response decoder, row index validation, normalization and the fake-provider regression. The decoder reads long integer components directly as Decimal and keeps ordinary row indices as integers. The regression sends both numeric encodings as raw JSON through the in-process transport with the socket guard active.

Both encodings returned identical float32 rows with direction `[0.6, -0.8]` and unit length. A separate run set `PYTHONINTMAXSTRDIGITS=640` at startup and confirmed the default JSON decoder rejected a 641-digit integer before and after the provider test in the same process. The provider uses a per-response parser hook and never changes the interpreter limit.

No new findings. WR-01 through WR-03 remain resolved.

## CFG-006 corrective round at 10259e0

Reviewed the reply decoder, validator, role callback, return path and provider-interface regressions. The schema and role check receive the same decoded object that the caller receives. The decoder retains fractional values as Decimal and converts integral exponent tokens within the digit limit to integers.

The offline transport recorded two requests when the probability check rejected `1.0000000000000001`. With an exclusive minimum of one, a single request returned that exact decimal. Both `1e309` and its plain integer encoding returned the expected integer after one request each. The transport uses HTTPX MockTransport under the repository's socket guard.

All 36 structured-reply tests passed. No new findings in this correction. WR-01 through WR-03 are closed.

## CFG-004 corrective round at 8cc5fbe

Reviewed the parent-side reservation in `mcp_query_safety.py`, the semaphore registry in `providers.py`, and the public MCP regression and its offline fixture. The SQL path acquires the same role semaphore as the semantic search client before starting its embedding worker. The acquisition is bounded by the remaining query deadline. The exit stack holds the reservation until the worker has been reaped, including when an error interrupts the query.

The focused regression passed. Both tools returned the expected transcript on one MCP server. The fake recorded four nonoverlapping request intervals across two processes, including two dimension probes. HTTPX MockTransport supplied every response with the fixture's socket guard active in both processes.

No new findings. All previous findings remain resolved.
