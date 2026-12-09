---
phase: 27-mcp-server-ticket-58-mcp-001
verified: 2026-12-09T18:05:20Z
status: passed
score: 8/8 phase plan truths verified
covered_files: [".planning/phases/27-mcp-server-ticket-58-mcp-001/27-01-PLAN.md", ".planning/phases/27-mcp-server-ticket-58-mcp-001/27-01-SUMMARY.md", ".planning/phases/27-mcp-server-ticket-58-mcp-001/27-02-PLAN.md", ".planning/phases/27-mcp-server-ticket-58-mcp-001/27-02-SUMMARY.md", "README.md", "pyproject.toml", "src/mnv/cli.py", "src/mnv/mcp_embed_worker.py", "src/mnv/mcp_fetch.py", "src/mnv/mcp_query.py", "src/mnv/mcp_query_safety.py", "src/mnv/mcp_search.py", "src/mnv/mcp_server.py", "src/mnv/semantic.py", "src/mnv/store.py", "tests/conftest.py", "tests/test_console_script.py", "tests/test_mcp_fetch_payload.py", "tests/test_mcp_query.py", "tests/test_mcp_query_safety.py", "tests/test_mcp_retrieval.py", "tests/test_mcp_search_payload.py", "tests/test_mcp_server.py", "uv.lock"]
covered_digest: "v4:sha256:c1daa1fcc3b218d9eaee8d61b4d0940644ac4f1f0263f261f96efae5456b2511"
behavior_unverified: 0
overrides_applied: 0
decision_coverage: {honored: 0, total: 0, not_honored: []}
---

# Phase 27 verification

The server at `93da0ec` passed all six [MCP-001 scenarios](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server). This initial verification exercised the production handlers on temporary hash stores using the installed Python SDK and CLI.

## Scenario evidence

`uv run --offline pytest -q tests/test_mcp_server.py` passed all 24 cases in 14.69 seconds. The following named tests exercised the six scenarios.

| OpenSpec scenario | Result | Observed evidence |
| --- | --- | --- |
| The tool list | Verified | `test_tool_list` compared the four discovered names with `describe_schema`, `fetch`, `run_query`, and `semantic_search` and required a true read-only hint for each. |
| Over stdio | Verified | `test_stdio_search` launched the installed command with a custom store via `mcp.StdioServerParameters`. Searching for “status page” returned at least one result from the sample meetings. |
| Tool results are JSON | Verified | Four cases of `test_tool_results_are_json` checked the SDK success flag and parsed the first text item as a JSON object. |
| Transcript text is marked untrusted | Verified | `test_transcript_descriptions` found both trust phrases in each of the query, search, and fetch descriptions returned by SDK discovery. |
| No store | Verified | Both cases of `test_missing_store` observed exit 1, empty stdout, one stderr line containing `run mnv ingest first`, and an empty store directory after exit. |
| New meetings are seen without a restart | Verified | `test_live_ingest` observed meeting counts 2 and 3 using one connected client across a separate ingest process. `test_failed_call_releases_store` also successfully ingested after a query error on the same session. |

## Production wiring and plan coverage

- **SDK and entry point.** Installed distribution metadata identified `mcp 2.3.0` and its `modelcontextprotocol/python-sdk` repository. The manifest and lock resolve that distribution. In `src/mnv/cli.py`, the store-file check precedes `create_server(args.store).run(transport="stdio")`. The factory constructs `mcp.server.mcpserver.MCPServer`. In-process, explicit-store stdio and default-store stdio initialization tests all passed.
- **Connections.** The factory captures the store path. Schema and SQL use context-managed fresh readers from `open_read_store`. Search and fetch request the guarded reader in their respective handlers. The helper sets DuckDB read-only mode. The live ingest tests above observed reader release after success and failure. The active-reader integration test ran all four tools against the same guarded configuration.
- **Schema and query.** `schema_catalogue` reads table descriptions and counts and returns the functions and examples. Its adapter adds limits from the query executor. The query adapter calls the single-SELECT executor and returns its measured JSON text with columns, rows, row count and truncation flag. `test_schema_ranking_example_uses_stored_embedder` executed a returned example, and `test_run_query_keeps_guarded_response_budget` observed truncation.
- **Retrieval and errors.** The search adapter forwards query, layer, limit and optional meeting ID to the ranking implementation. Fetch uses stored rows and relationship IDs to produce item, parent and children. The registered tools call the production implementations directly. Cases of `test_tool_error_prefix` checked SDK error flags and tool-qualified messages for rejection, timeout, invalid input, unknown ID and query error. The adapters raise the SDK's `ToolError`.
- **Client documentation.** The README gives the ingest command, a stdio client configuration, relative and absolute path guidance, and instructions for handling untrusted transcript text. Its launch arguments match the tested command.
- **GSD checks.** Both plans map to MCP-001, the sole roadmap requirement for phase 27. GSD artifact checks passed 6/6 and 3/3. Its literal-path key-link check recognized the manifest link. Direct inspection of dotted Python imports, CLI dispatch, real SDK calls and subprocess ingestion confirmed the other five links. The phase has no CONTEXT.md decisions or shell probes. The MCP-001 test file includes substantive assertions and no skip or xfail markers. No unresolved debt markers surfaced in the reviewed source or tests.

## Notes

The verification worker ran `MNV_EMBEDDER=hash HF_HUB_OFFLINE=1 uv run --offline pytest -q` on the reviewed checkout. The full default suite finished with 604 passed and 2 deselected in 35.51 seconds (exit 0). It includes the previously failing integration cases, the CLI ranking comparison, and the fetch parent/children checks. Lint and the offline lock check also passed.

The code review at `93da0ec` records two fixes and zero open findings. The harness retains responsibility for dependency approval before merge.

## Ticket 58 corrective integration

Worker verification at code commit `0e4a7f0` covered the corrections following the failed independent verdict at `df36f0a`. The 37 targeted cases passed in 20.32 seconds. They include all 24 original server cases, three exact DuckDB binder diagnostics, and a deliberately delayed hash worker whose PID was gone after timeout and an immediate follow-up query. The registered fetch tool rejected the ingested cross-layer collision for default, parent and children expansion. The [corrective verification](../../quick/261210-0tc-integrate-corrected-mcp-query-executor-a/261210-0tc-VERIFICATION.md) records the default gate on the corrected checkout.

## Milestone closeout verification

Verified on merged `main` at `1fe57a5e8ed5b793fc520fe99b43bc4978063e84`. Implementation PR #66 is merged. The milestone integration review traced MCP-001 through `tests/test_mcp_server.py` and `tests/test_console_script.py`. Locked offline sync, Ruff, 726 default tests and four opt-in model tests passed. See the v5.0 milestone audit for the cross-phase evidence.

The phase-level evidence above was recorded on `2026-12-09T16:37:49.524968+00:00` with fingerprint `v4:sha256:8a1fcde519c8d1383e2c7ddf81081b88175e89783a3998817b86219984c85eed`.
