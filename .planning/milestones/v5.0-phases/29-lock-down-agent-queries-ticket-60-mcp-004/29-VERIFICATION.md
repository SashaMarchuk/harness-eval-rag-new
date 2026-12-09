---
phase: 29-lock-down-agent-queries-ticket-60-mcp-004
verified: 2026-12-09T18:05:20Z
status: passed
score: 8/8 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-01-PLAN.md", ".planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-01-SUMMARY.md", ".planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-02-PLAN.md", ".planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-02-SUMMARY.md", "pyproject.toml", "src/mnv/mcp_embed_worker.py", "src/mnv/mcp_query_safety.py", "src/mnv/mcp_server.py", "tests/test_mcp_query_safety.py", "tests/test_mcp_query_safety_core.py", "uv.lock"]
covered_digest: "v4:sha256:8b842ccec0d28d8eba7294e1825e28de03804cf4b20cc3829da256887c881e08"
---

# Phase 29 verification

Both phase plans reference [MCP-004](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-004-query-safety-limits). The following evidence comes from the current implementation and tests on a temporary hash-ingested store.

| Check | Status | Observed evidence |
| --- | --- | --- |
| Registered query and ordered reads | Verified | `test_registered_query_read` used the SDK client to list and call the tool and returned ordered corpus data. `test_guarded_store_read` exercised parser-classified reads and observed the settings `read_only`, false, true. |
| Statement gate and store integrity | Verified | The executor uses `extract_statements`, counts parsed statements, and checks DuckDB's SELECT type before binding. All 13 SDK cases in `test_rejected_statement_preserves_sha256` checked the error flag, rejection marker and identical before/after file digest, including empty, malformed, mixed and multiple inputs. |
| Execution errors and file isolation | Verified | `test_query_error_keeps_duckdb_diagnostic` observed the missing-column binder message and error flag. Three cases in `test_constant_binder_diagnostic` matched the direct DuckDB diagnostic exactly after the SDK error prefix, including inside an embed argument and alongside a valid embed call. Both `test_external_read_and_listing_denied` cases observed disabled filesystem access, unchanged digest and absence of fixture contents or directory-entry markers in every response item. The adapter raises SDK `ToolError` on each failure path. |
| Fetch and row counts | Verified | `test_fetch_consumption_bound` observed one `fetchmany(101)`. `test_client_row_cap` compared actual rows and metadata across the 100-row boundary, including larger input with explicit SQL limits. |
| Serialized character count | Verified | `test_client_output_cap` checked the actual SDK text, whole retained rows and truncation, including three retained 5,000-character cells, a 20,000-character exact fit, escaped text and Unicode. The serializer measures the ordered prefix after cell formatting. |
| Interruption and recovery | Verified | `test_client_query_timeout` measured the specified cross join, asserted a timeout error between 5 and 10 seconds and read a row on the same client afterward. The SDK test `test_client_timeout_stops_embedding` recorded the PID inside a hash backend delayed for 30 seconds. It received the five-second timeout, completed the same-client read in under one second and confirmed the worker process had exited. Timer lifecycle and worker-queue deadline tests also passed. |
| Constant arguments and embedding limits | Verified | `test_client_embed_rejects_columns` measured zero backend calls for column input, verified store digest and successfully queried again. `test_embed_binds_constants_only` accepted literal and foldable text. `test_client_embed_budget` accepted eight texts and 1,000 characters, rejected nine and 1,001, and counted calls at the backend. |
| Per-query memoization | Verified | `test_client_embed_memoization` measured one hash-backend call for duplicate expressions over three rows and one fresh call on the next request. Ranking, grouped join and vector display passed in `test_client_query_compatibility`. |

## Wiring and validation

The SDK fixture dispatches through `create_server(store)` to `execute_query`. The guard binds the parsed statement on its locked, read-only DuckDB connection. A second bind removes only the embed argument's foldability check when diagnosing a constant-expression error. The store backend starts on its first admitted text. Its worker shares the request deadline, is killed on expiry and is reaped before the query lock is released. `test_client_embed_from_stdin` exercised this path from an SDK host with no script file.

Worker verification covers code commit `3c9095236ba41702bfde8533af9f42403287ca5a`. The independent harness verdict for the corrected candidate is pending.

- `uv sync --locked --offline` resolved 55 packages and checked 51.
- `uv run ruff check .` reported all checks passed.
- `uv run pytest -q tests/test_mcp_query_safety.py tests/test_mcp_query_safety_core.py --durations=4` passed 77 tests in 18.97 seconds. The blocked embedding and recovery test took 5.02 seconds.
- `uv run pytest` passed 622 tests with 2 model tests deselected in 37.26 seconds.
- `git diff --check 919225ecc62b4f3b5afa51c7ab4cde6573808bc9 HEAD` exited zero.

## Milestone closeout verification

Verified on merged `main` at `1fe57a5e8ed5b793fc520fe99b43bc4978063e84`. Implementation PR #67 is merged. The milestone integration review traced MCP-004 through `tests/test_mcp_query_safety.py` and `tests/test_mcp_query_safety_core.py`. Locked offline sync, Ruff, 726 default tests and four opt-in model tests passed. See the v5.0 milestone audit for the cross-phase evidence.

The phase-level evidence above was recorded on `2026-12-09T16:22:39Z` with fingerprint `v4:sha256:509805b4de09195df53edce33b99695bebd90231df168cabfcb8fef6c90d6687`.
