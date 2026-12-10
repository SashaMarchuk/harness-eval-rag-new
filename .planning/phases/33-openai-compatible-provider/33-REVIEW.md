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
