---
phase: 43-mcp-tools-on-stdio
verified: 2026-12-25T11:25:47Z
status: passed
score: 11/11 must-haves verified
covered_files: [".planning/phases/43-mcp-tools-on-stdio/43-01-PLAN.md",".planning/phases/43-mcp-tools-on-stdio/43-01-SUMMARY.md",".planning/phases/43-mcp-tools-on-stdio/43-02-PLAN.md",".planning/phases/43-mcp-tools-on-stdio/43-02-SUMMARY.md",".planning/phases/43-mcp-tools-on-stdio/43-03-PLAN.md",".planning/phases/43-mcp-tools-on-stdio/43-03-SUMMARY.md",".planning/phases/43-mcp-tools-on-stdio/43-04-PLAN.md",".planning/phases/43-mcp-tools-on-stdio/43-04-SUMMARY.md","README.md","openspec/changes/add-enrichment-and-access/specs/mcp/spec.md","openspec/changes/add-enrichment-and-access/tasks.md","src/mnv/cli.py","src/mnv/config.py","src/mnv/find.py","src/mnv/mcp_describe.py","src/mnv/mcp_fetch.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/store.py","tests/conftest.py","tests/test_config.py","tests/test_find.py","tests/test_mcp_fetch_payload.py","tests/test_mcp_query.py","tests/test_mcp_retrieval.py","tests/test_mcp_search_payload.py","tests/test_mcp_server.py"]
covered_digest: "v4:sha256:2919c12e53037a2e3a20deab17ce6bb1049c825a03e6cbe7f43129d190c55174"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 11/11
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 43 verification · MCP tools on stdio

**Passed.** Both [roadmap checks](../../ROADMAP.md) passed. The four plans contributed 11 checks. Re-verification at `128c2d3` (incremental stdio review) found no regressions. The source and tests match `4a4b76d` (initial verification).

[Task group 2](../../../openspec/changes/add-enrichment-and-access/tasks.md) and the [MCP delta](../../../openspec/changes/add-enrichment-and-access/specs/mcp/spec.md) define the scope. Scenario numbers below follow each section's source order. All eight IDs appear in the plans. No additional phase requirements or manual checkpoints surfaced.

## Evidence by plan and scenario

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` with the named tests below passed 48 cases in 18.88 seconds. The selection excluded 113 unrelated cases in those files. File names omit the `tests/test_mcp_` prefix except for `test_find.py`.

| Plan check | OpenSpec | Result and observed evidence |
| --- | --- | --- |
| 01.1 | MCP-001 §1, MCP-011 §1 | VERIFIED · `server.py` tests `test_tool_list`, `test_stdio_default_store` and `test_describe_model2vec_without_weights` confirmed four tools locally and three in index mode. In `query.py`, `test_remote_describe_omits_sql` found three tools, no schema and zero provider requests. |
| 01.2 | MCP-007 §2, MCP-002 | VERIFIED · `test_stdio_default_store` returned Engineering, three meetings, both date bounds and hash metadata. `test_describe_search_examples` executed three calls. In `query.py`, `test_schema_lists_the_layers` matched DuckDB counts, column types, functions and limits. |
| 01.3 | MCP-001 §§5–6, MCP-011 §2 | VERIFIED · In `server.py`, `test_missing_store` saw exit 1 and one ingest hint for the explicit store. `test_live_ingest` saw 2 then 3. `test_failed_call_releases_store` ingested after a query error. `test_read_only_server_connection` caught DuckDB's read-only error on DELETE. |
| 02.1 | MCP-008 §1, MCP-005 | VERIFIED · In `search_payload.py`, `test_search_paging_and_cli` matched the CLI order, title, date, speaker, time, collection, score and 200-character prefix. `test_search_scope_filters_and_cap` isolated Ada on January 25 in eng. |
| 02.2 | MCP-008 §§2–3 | VERIFIED · The paging test counted 10, 10 and 5 results with 25 unique IDs. `test_search_invalid` received an SDK error listing all seven types for paragraph. `server.py` test `test_describe_limit_matches_search` saw two hits and a cursor. |
| 02.3 | MCP-008 §4 | VERIFIED · In `search_payload.py`, `test_search_commitment_cites_its_own_meeting` published a commitment into DuckDB. The SDK returned one commitment for Ada, “Update status page”, at 00:01:18. Bob and the earlier date returned none. In `tests/test_find.py`, `test_enriched_ranking_uses_stored_text_and_vectors` varied text and vectors independently across three types. |
| 03.1 | MCP-009 §1, MCP-006 | VERIFIED · In `fetch_payload.py`, `test_get_window_parent` matched citation fields against DuckDB. `test_get_hierarchy_and_formats` exercised children. `test_get_enriched_items` followed search IDs for three types, checked cross-segment ranges and found no embeddings. |
| 03.2 | MCP-009 §1 | VERIFIED · The parent test matched the segment ID. `test_get_neighbours` and `test_get_transcript_order` checked both boundaries, tied times and stored order for adjacent turns. |
| 04.1 | MCP-001 §§1, 3–4, MCP-011 §1 | VERIFIED · In `server.py`, `test_tool_list` checked every read-only hint. `test_tool_results_are_json` decoded four successful calls. `test_transcript_descriptions` checked both warning phrases. `test_sql_discovery_tracks_store_replacement` observed SQL disappear, reject a direct call and return after restoration. |
| 04.2 | MCP-002, MCP-005, MCP-006 | VERIFIED · Exact tool lists excluded `describe_schema`, `semantic_search` and `fetch`. The schema comparison, typed search and expanded get calls above exercised each replacement. README.md line 253 maps all three argument changes. |
| 04.3 | MCP-001 §2, MCP-007 §2, MCP-008, MCP-009 | VERIFIED · In `server.py`, `test_stdio_search` launched the installed executable and opened a “status page” hit by ID. In `query.py`, `test_all_examples_return_rows` and `test_one_example_ranks_by_meaning` executed the published SQL, including cosine ranking with embed. |

## Artifacts, wiring and data flow

GSD verified all eight artifact entries. Its four path-based link checks missed Python module references. Direct inspection and the SDK tests above confirmed all four calls.

| Plan | Verified call path | Data source |
| --- | --- | --- |
| 01 | `src/mnv/cli.py:465–467` imports and calls `mcp_server.create_server` over stdio. | `mcp_describe.py` aggregates meetings and reads the live catalogue. |
| 02 | `tests/test_mcp_search_payload.py:175–186` imports and calls `register_search` before SDK dispatch. | `mcp_search.py` calls `find.py` with filters and reads ranked rows. |
| 03 | `tests/test_mcp_fetch_payload.py:22–27` calls `mcp_fetch.register_get` before SDK dispatch. | `mcp_fetch.py:245–264` opens each scoped store and resolves IDs. |
| 04 | `src/mnv/mcp_server.py` imports and calls `register_search` and `register_get` on the returned server. | `mcp_query_safety.py:67–79` checks the live embedder. All four paths use `store.py:73–78` with read-only access. |

## Test quality and remaining scope

No disabled scenario tests, circular-only assertions, unresolved debt markers or stub handlers surfaced. SQL reads, literal expected values and the subprocess client provided independent checks. No separate shell probes or phase context decisions were present.

Phase 45 covers the HTTP cases in MCP-007 §1 and MCP-009 §2 and the HTTP documentation in task group 4. No stdio gaps or human checks remain.

## Additional behavioral checks

`tests/test_mcp_retrieval.py::test_stdio_search_across_configured_collections` used a custom index directory. The subprocess listed three tools, searched both collections and returned a finance item and parent after filtering.

For MCP-008 §4, `tests/test_mcp_retrieval.py::test_enriched_commitment_search_and_get` ran enrichment with recorded replies. The server returned one commitment for Omar, “Prepare the release notes”. Search and get agreed on the 17-second citation.

## Full offline checks

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` passed 2,276 tests in 240.65 seconds. The default selection excluded five tests. `uv run ruff check .` passed.
