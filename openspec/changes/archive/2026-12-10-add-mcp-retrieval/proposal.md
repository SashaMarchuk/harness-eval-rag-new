# Add MCP retrieval (milestone 5)

## Why
Milestone 4 stores every meeting in three embedded layers. People now ask questions through AI assistants (Claude, Codex, other MCP clients), not through a search box. A fixed set of narrow tools ("find meeting by date", "find speaker") breaks as soon as a question does not fit one of them. A model fine-tuned behind the server costs data, training and upkeep.

The modern approach is agentic retrieval. The server describes its data, and the calling agent writes its own query. It can filter, join, group and rank by meaning in one statement, then widen from an utterance to its segment and meeting. The server keeps it safe: read-only, one statement, bounded rows, time and output.

## What changes
- A local MCP server, `mnv mcp`, over stdio, built on the official MCP Python SDK (MCP-001).
- `describe_schema`: tables, columns, functions, limits and worked example queries, so the agent can plan (MCP-002).
- `run_query`: the agent's own read-only SQL over the layer store, with an `embed(text)` function for vector ranking (MCP-003).
- Safety limits on agent queries (MCP-004).
- `semantic_search`: a simple meaning-based search across layers, for agents that do not want to write SQL (MCP-005).
- `fetch`: get one item by id and widen it to its parent or children (MCP-006).
- A retrieval eval set of 20 questions with expected meetings and utterances, a command `mnv eval`, and pass thresholds checked in CI (EVAL-001).
- New dependency: `mcp` (the official Python SDK, version 2).

## Impact
- New code under `src/mnv/` and new tests. `pyproject.toml` and `uv.lock`: one new runtime dependency.
- README.md: how to add the server to an MCP client (`mnv mcp --store index`).
- Builds on milestone 4 (`add-layered-embeddings`): the store, the embedders and the ranking of SEM-001.
- No change to the BM25 search, the HTTP API or the web page.

## Non-goals
- No HTTP transport, no authentication and no remote access. The server is local and runs over stdio for one user.
- No writes through MCP: no ingest tool. Transcripts are added with `mnv ingest`.
- No LLM inside the server. No eval of how well a given LLM writes queries; that needs an API key and is out of scope for CI.
