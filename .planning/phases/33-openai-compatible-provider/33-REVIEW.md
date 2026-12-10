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
