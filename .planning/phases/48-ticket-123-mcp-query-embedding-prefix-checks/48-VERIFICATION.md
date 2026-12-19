---
phase: 48-ticket-123-mcp-query-embedding-prefix-checks
verified: 2026-12-19T22:43:21Z
status: passed
score: 3/3
behavior_unverified: 0
overrides_applied: 0
covered_files: [
  ".planning/phases/48-ticket-123-mcp-query-embedding-prefix-checks/48-01-PLAN.md",
  ".planning/phases/48-ticket-123-mcp-query-embedding-prefix-checks/48-01-SUMMARY.md",
  "src/mnv/mcp_embed_worker.py",
  "src/mnv/mcp_query.py",
  "src/mnv/mcp_query_safety.py",
  "src/mnv/semantic.py",
  "src/mnv/store.py",
  "tests/conftest.py",
  "tests/test_mcp_query.py"
]
covered_digest: "v4:sha256:bbe1d14b95e74202edb7aa28244b89b2b6e4f19c8bc067419f0f742df82fb8cb"
---

# Phase 48 verification

Verified commit `03890b8` against [STO-002](../../../openspec/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent) for ticket 123. All three plan truths passed.

| Fixture case | Direct callback | Guarded MCP SQL |
| --- | --- | --- |
| Matching | Returned a vector of length 1024 | Returned `[[1024]]` from `array_length(embed('billing'))` |
| Changed document prefix only | Raised `StoreError` naming `document_prefix`, zero requests | Returned a tool error naming `document_prefix`, zero requests |
| Changed query prefix only | Raised `StoreError` naming `query_prefix`, zero requests | Returned a tool error naming `query_prefix`, zero requests |

Both matching cases recorded exactly two provider inputs in order, `["dimension probe"]` and `["query: billing"]`. In every case the direct request log was empty after callback construction. The guarded client returned `[[1]]` for `SELECT 1` with an empty request log.

## Implementation and test evidence

- `tests/conftest.py:94` ingests a synthetic transcript and clears the mock request log after ingest. The fixture at `tests/test_mcp_query.py:364` changes one configuration key per mismatch. The two tests at lines 377 and 410 compare complete request logs and exercise the callback and the public stdio MCP tool respectively.
- `mcp_query.py:171` reads the snapshot from DuckDB. Its lazy callback passes the mapping to the shared loader at line 179. In `semantic.py:69–88` both keys are compared to role options before the provider backend is constructed.
- `mcp_query_safety.py:109` reads the same metadata. Lines 199–225 send it separately from role options over stdin to `mnv.mcp_embed_worker`. At `mcp_embed_worker.py:24` the worker supplies the snapshot to the shared loader. The passing guarded tests used this subprocess.
- GSD's artifact check found the planned test file. Its key-link query returned “Target not referenced in source” for all three links. Inspection of the Python imports, subprocess invocation, and arguments above established each connection, and the runtime matrix exercised each one. The modified modules and tests contained no unresolved debt markers.

## Checks

| Command | Result |
| --- | --- |
| `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v` | 6 passed, 24 deselected in 4.58 s |
| `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest` | 2,135 passed, 5 model tests deselected in 187.24 s |
| `UV_OFFLINE=1 uv run ruff check .` | All checks passed |

No acceptance gaps or human verification items.
