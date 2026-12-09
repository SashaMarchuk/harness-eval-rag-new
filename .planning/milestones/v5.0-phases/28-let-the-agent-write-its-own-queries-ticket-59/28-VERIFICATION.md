---
phase: 28-let-the-agent-write-its-own-queries-ticket-59
verified: 2026-12-09T18:05:20Z
status: passed
score: 3/3 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/28-let-the-agent-write-its-own-queries-ticket-59/28-01-PLAN.md", ".planning/phases/28-let-the-agent-write-its-own-queries-ticket-59/28-01-SUMMARY.md", "src/mnv/mcp_query.py", "src/mnv/mcp_query_safety.py", "src/mnv/mcp_server.py", "src/mnv/semantic.py", "tests/test_mcp_query.py", "tests/test_mcp_query_safety.py", "tests/test_mcp_query_safety_core.py"]
covered_digest: "v4:sha256:11bda90538f166a0c9e5687c42f666b830ee23daf88bba73549ee9222492e0f2"
---

# Phase 28 verification

**Passed at commit `40106b1`.** The three plan outcomes passed through the public MCP client. The roadmap assigns six scenarios to this phase. Their definitions are in the [MCP delta spec](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md).

## Scenario evidence

Each named test below ingested the sample transcripts using the hash backend, connected via `mcp.Client(create_server(store.parent))`, and decoded the response from `call_tool`.

| Spec | Public client test | Verified result |
| --- | --- | --- |
| MCP-002 | `test_schema_lists_the_layers` | Returned row counts of 3 meetings, 6 segments, 28 utterances and 3 store metadata entries. All column names and types matched DuckDB's own catalogue. Each column had a one-line description. The schema identified both ranking functions and `hash-256-v1` with 256 dimensions. Published limits matched one SELECT, 100 rows, 20,000 characters, five seconds, and eight constant embed texts of up to 1,000 characters each. |
| MCP-002 | `test_all_examples_return_rows` | Every published question had text. Each of the three supplied SQL queries returned at least one row through `run_query`, and each reported count equaled the row list length. |
| MCP-002 | `test_one_example_ranks_by_meaning` | The example containing both `embed(` and `array_cosine_similarity(` executed and returned rows. |
| MCP-003 | `test_rank_utterances_by_meaning` | Returned the sole `utterance_id` `2026-11-17-incident-retro#u0002`, count 1, and `truncated=false`. The test selected model2vec in the environment and disallowed its initialization, confirming selection of the store's backend. |
| MCP-003 | `test_filter_and_join` | Priya's filtered join and aggregation returned the ordered title/count pairs `2026-11-17-incident-retro` (3) and `Weekly sync — 2026-11-03` (4), with columns `title` and `n`, count 2, and `truncated=false`. |
| MCP-003 | `test_vectors_are_not_dumped` | The embedding cell was the literal string `<vector 256>`. Sixteen floats remained an array, both 17-float cells became `<vector 17>`, and 17 strings remained an array. Empty results reported count 0. A 101-row query returned count 100 and `truncated=true`. |

## Execution and wiring

Ran `uv run --offline pytest -q tests/test_mcp_query.py tests/test_mcp_query_safety.py tests/test_mcp_query_safety_core.py`. **87 passed in 35.46 seconds**, exit 0. This includes both existing safety suites covering statement rejection, store integrity, external access, timeout and output limits, and constant embedding arguments.

GSD's artifact check passed for all three declared files. Its key-link matcher did not recognize the Python imports. Source inspection and passing runtime tests verified all three links:

- The client fixture in `tests/test_mcp_query.py` imports the public factory and invokes registered tools.
- In `src/mnv/mcp_server.py`, `describe_schema` calls `schema_catalogue`, which reads column metadata and row counts from the opened DuckDB store. The same server's `run_query` calls `safety.execute_query` with `format_cell` and a deadline.
- The bounded executor calls `make_query_embedder`. This helper calls `semantic.read_stored_embedder` to resolve the backend and reads the dimension from the store. The embedding callback uses that backend to produce the query vector. The executor serializes the actual result rows after cell formatting.

The checks verify schema discovery and example execution, semantic ranking and grouped counts, and vector formatting and row accounting. No acceptance gaps or human checks remain.

## Milestone closeout verification

Verified on merged `main` at `1fe57a5e8ed5b793fc520fe99b43bc4978063e84`. Implementation PR #64 is merged. The milestone integration review traced MCP-002, MCP-003 through `tests/test_mcp_query.py`. Locked offline sync, Ruff, 726 default tests and four opt-in model tests passed. See the v5.0 milestone audit for the cross-phase evidence.

The phase-level evidence above was recorded on `2026-12-09T16:05:08Z` with fingerprint `v4:sha256:e46691f19ab305106b2bd1bfd9f26298d0350072e7600e60d1f65446e14a22e7`.
