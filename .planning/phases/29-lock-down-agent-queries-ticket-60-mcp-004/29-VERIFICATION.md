---
phase: 29-lock-down-agent-queries-ticket-60-mcp-004
verified: 2026-12-09T15:39:47Z
status: passed
score: 8/8 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files:
  - .planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-01-PLAN.md
  - .planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-01-SUMMARY.md
  - .planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-02-PLAN.md
  - .planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-02-SUMMARY.md
  - pyproject.toml
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_server.py
  - tests/test_mcp_query_safety.py
  - tests/test_mcp_query_safety_core.py
  - uv.lock
covered_digest: "v4:sha256:e26ec1ddbbeedd04a83e71c07c12dc6f5e71c5bc7cf27d9f0747473cad76986c"
---

# Phase 29 verification

Both phase plans reference [MCP-004](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-004-query-safety-limits). The following evidence comes from the current implementation and tests on a temporary hash-ingested store.

| Check | Status | Observed evidence |
| --- | --- | --- |
| Registered query and ordered reads | Verified | `test_registered_query_read` used the SDK client to list and call the tool and returned ordered corpus data. `test_guarded_store_read` exercised parser-classified reads and observed the settings `read_only`, false, true. |
| Statement gate and store integrity | Verified | The executor uses `extract_statements`, counts parsed statements, and checks DuckDB's SELECT type before binding. All 13 SDK cases in `test_rejected_statement_preserves_sha256` checked the error flag, rejection marker and identical before/after file digest, including empty, malformed, mixed and multiple inputs. |
| Execution errors and file isolation | Verified | `test_query_error_keeps_duckdb_diagnostic` observed the missing-column binder message and error flag. Both `test_external_read_and_listing_denied` cases observed disabled filesystem access, unchanged digest and absence of fixture contents or directory-entry markers in every response item. The adapter raises SDK `ToolError` on each failure path. |
| Fetch and row counts | Verified | `test_fetch_consumption_bound` observed one `fetchmany(101)`. `test_client_row_cap` compared actual rows and metadata across the 100-row boundary, including larger input with explicit SQL limits. |
| Serialized character count | Verified | `test_client_output_cap` checked the actual SDK text, whole retained rows and truncation, including three retained 5,000-character cells, a 20,000-character exact fit, escaped text and Unicode. The serializer measures the ordered prefix after cell formatting. |
| Interruption and recovery | Verified | `test_client_query_timeout` measured the specified cross join, asserted a timeout error between 5 and 10 seconds and read a row on the same client afterward. Its whole test call took 5.84 seconds. `test_deadline_interrupts_real_query_and_closes_connection` took 5.15 seconds including its follow-up read. Timer lifecycle and worker-queue deadline tests also passed. |
| Constant arguments and embedding limits | Verified | `test_client_embed_rejects_columns` measured zero backend calls for column input, verified store digest and successfully queried again. `test_embed_binds_constants_only` accepted literal and foldable text. `test_client_embed_budget` accepted eight texts and 1,000 characters, rejected nine and 1,001, and counted calls at the backend. |
| Per-query memoization | Verified | `test_client_embed_memoization` measured one hash-backend call for duplicate expressions over three rows and one fresh call on the next request. Ranking, grouped join and vector display passed in `test_client_query_compatibility`. |

## Wiring and validation

The public SDK fixture calls `create_server(store)` and dispatches `run_query`. The registered handler at `src/mnv/mcp_server.py:21` passes its store and deadline to `execute_query`. The executor imports `STORE_FILE` and opens that file at `src/mnv/mcp_query_safety.py:66`. The returned text comes from the cursor's actual rows at lines 148–162. Core tests import the same executor and instrument its fetch. GSD's artifact checks passed for both plans. Its four path-based link checks reported no references, so each link was verified through the Python imports, calls and passing runtime tests above.

- `uv run --offline pytest -q tests/test_mcp_query_safety.py tests/test_mcp_query_safety_core.py --durations=3` — 72 passed in 13.93 seconds.
- `uv run --offline pytest -q` — 617 passed, 2 deselected in 39.52 seconds.
- `uv run --offline ruff check .` — all checks passed.

No acceptance gaps or human-verification items.
