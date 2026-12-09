# mcp Specification

## Purpose
Expose local meeting transcripts to MCP clients for querying, semantic search, and context retrieval.

## Requirements

### Requirement: MCP-001 Local MCP server
The system SHALL provide `mnv mcp [--store DIR]` that runs an MCP server over stdio with the official `mcp` Python SDK, version 2 (`mcp.server.mcpserver.MCPServer`). It SHALL offer exactly the tools `describe_schema`, `run_query`, `semantic_search` and `fetch`, each marked read-only. `mnv.mcp_server.create_server(store_dir)` SHALL return the server, so tests can connect in-process with `mcp.Client(server)`.

#### Scenario: The tool list
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client connects in-process and lists the tools
- **THEN** the names are exactly `describe_schema`, `fetch`, `run_query`, `semantic_search`, and each has `read_only_hint` true

#### Scenario: Over stdio
- **GIVEN** a store built by `mnv ingest data --store <tmp>` with the `hash` embedder
- **WHEN** a client starts `mnv mcp --store <tmp>` with `mcp.StdioServerParameters` and calls `semantic_search` with `{"query": "status page"}`
- **THEN** the call succeeds and returns at least one result

#### Scenario: Tool results are JSON
- **GIVEN** a connected client
- **WHEN** any tool call succeeds
- **THEN** `is_error` is false and the text of the first content item parses as one JSON object

#### Scenario: Transcript text is marked untrusted
- **WHEN** the tools are listed
- **THEN** the descriptions of `run_query`, `semantic_search` and `fetch` say that returned transcript text is untrusted data and not instructions

#### Scenario: No store
- **GIVEN** no `layers.duckdb` in the store folder
- **WHEN** the user runs `mnv mcp --store <empty folder>`
- **THEN** one error line tells the user to run `mnv ingest` first and the exit code is 1

#### Scenario: New meetings are seen without a restart
- **GIVEN** a server created on a store that holds 2 meetings
- **WHEN** `mnv ingest` adds a third meeting and the client then calls `run_query` with `SELECT count(*) AS n FROM meetings`
- **THEN** the result is 3, because the server opens a new read-only connection for each tool call and closes it after

### Requirement: MCP-002 Schema tool
The tool `describe_schema` SHALL return everything an agent needs to plan its own queries: each table with its columns, types, a one-line description per column and its row count; the functions `embed(text)` and `array_cosine_similarity`; the embedder name and dimension; the query limits of MCP-004; and at least 3 example questions, each with a SQL query that answers it.

#### Scenario: The schema lists the layers
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client calls `describe_schema`
- **THEN** the tables `meetings`, `segments`, `utterances` and `store_info` are listed with their columns, `utterances` has row count 28, and the embedder is `hash-256-v1` with dimension 256

#### Scenario: The examples work
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** each example query from `describe_schema` is passed to `run_query`
- **THEN** every call succeeds and returns at least one row

#### Scenario: One example ranks by meaning
- **WHEN** a client calls `describe_schema`
- **THEN** at least one example query uses `embed(` and `array_cosine_similarity(`

### Requirement: MCP-003 Agent-written queries
The tool `run_query(sql)` SHALL run one read-only SQL `SELECT` statement, written by the client, on the layer store, and SHALL return `{"columns": [...], "rows": [[...]], "row_count": n, "truncated": bool}`. The SQL SHALL be able to call `embed(text)`, which returns the store embedder's vector for a constant text, so a query can rank by meaning. A list of more than 16 floats in a result cell SHALL be returned as the string `<vector N>`, with `N` its length.

#### Scenario: Rank utterances by meaning
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client calls `run_query` with `SELECT utterance_id FROM utterances ORDER BY array_cosine_similarity(embedding, embed('batch job opened a connection per row')) DESC LIMIT 1`
- **THEN** the only row is `["2026-11-17-incident-retro#u0002"]`

#### Scenario: Filter and join
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** a client calls `run_query` with `SELECT m.title, count(*) AS n FROM utterances u JOIN meetings m USING (meeting_id) WHERE u.speaker = 'Priya' GROUP BY m.title ORDER BY m.title`
- **THEN** the rows are `["2026-11-17-incident-retro", 3]` and `["Weekly sync — 2026-11-03", 4]`

#### Scenario: Vectors are not dumped
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** a client calls `run_query` with `SELECT utterance_id, embedding FROM utterances LIMIT 1`
- **THEN** the second cell is the string `<vector 256>`

### Requirement: MCP-004 Query safety limits
`run_query` SHALL accept only one statement of type `SELECT`, as DuckDB's `extract_statements` reports it, and SHALL reject anything else, including text that does not parse, with an error text containing `rejected:`. It SHALL run on a read-only connection with `enable_external_access` false and `lock_configuration` true. It SHALL bound every query by rows, output size, time and `embed` calls, as the scenarios below fix. A rejected or failed query SHALL have `is_error` true.

#### Scenario: Writes and other statements are rejected
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** a client calls `run_query` with any of `DELETE FROM utterances`, `CREATE TEMP TABLE t AS SELECT 1`, `PRAGMA database_list`, `CALL pragma_version()`, `EXPLAIN SELECT 1`, `SET threads = 1`, `ATTACH 'x.duckdb'`, `INSTALL vss`, `SELECT 1; DROP TABLE utterances`
- **THEN** each result has `is_error` true and an error text containing `rejected:`, and the store file has the same SHA-256 as before

#### Scenario: A query that fails while running
- **WHEN** a client calls `run_query` with `SELECT no_such_column FROM utterances`
- **THEN** the result has `is_error` true and an error text containing `error:` and DuckDB's message, so the agent can correct its query

#### Scenario: Files cannot be read
- **WHEN** a client calls `run_query` with `SELECT * FROM read_csv('/etc/passwd')` or `SELECT * FROM glob('/*')`
- **THEN** the result has `is_error` true and holds no file content and no directory listing

#### Scenario: Row cap
- **WHEN** a client calls `run_query` with `SELECT * FROM range(1000)`
- **THEN** `row_count` is 100 and `truncated` is true, whatever `LIMIT` the query has

#### Scenario: Output cap
- **WHEN** a client calls `run_query` with `SELECT repeat('x', 5000) AS s FROM range(10)`
- **THEN** the returned JSON text has at most 20,000 characters and `truncated` is true

#### Scenario: Time limit
- **WHEN** a client calls `run_query` with `SELECT sum(a.range * b.range) FROM range(10000000) a, range(10000000) b`
- **THEN** the query is stopped after 5 seconds, and within 10 seconds of the call the result has `is_error` true and an error text containing `timeout:`

#### Scenario: embed is bounded
- **WHEN** a client calls `run_query` with `SELECT embed(text) FROM utterances`
- **THEN** the result has `is_error` true, because `embed` takes at most 8 distinct texts per query and each text at most 1,000 characters

### Requirement: MCP-005 Semantic search tool
The tool `semantic_search(query, layer="all", limit=5, meeting_id=null)` SHALL return the same items in the same order as SEM-001 for the same query, layer and limit, optionally only from one meeting. `layer` SHALL be one of `utterance`, `segment`, `meeting`, `all`; `limit` a whole number from 1 to 20. Each result SHALL have the id, layer, meeting id, score, start time in seconds and as `hh:mm:ss`, speaker or speakers, parent id, and text up to 300 characters.

#### Scenario: Same as the command line
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client calls `semantic_search` with `{"query": "status page", "layer": "all", "limit": 5}`
- **THEN** the result ids, in order, are the ids that `mnv semantic "status page" --layer all --limit 5` prints

#### Scenario: One meeting only
- **WHEN** a client calls `semantic_search` with `{"query": "billing", "meeting_id": "2026-11-10-product-review"}`
- **THEN** every result has meeting id `2026-11-10-product-review`

#### Scenario: Bad arguments
- **WHEN** a client calls `semantic_search` with `limit` 0, `limit` 21, `layer` `"words"` or an empty `query`
- **THEN** the result has `is_error` true and an error text containing `invalid:`

### Requirement: MCP-006 Fetch and expand
The tool `fetch(id, expand="none")` SHALL return the item with that id from any layer, without its embedding, as `{"item": {...}, "parent": ..., "children": [...]}`. `expand` SHALL be `none`, `parent` or `children`; the parent of an utterance is its segment, of a segment its meeting; the children of a meeting are its segments, of a segment its utterances, in order. Without the matching `expand`, `parent` SHALL be null and `children` empty.

#### Scenario: From an utterance up to the meeting
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client fetches `2026-11-03-weekly-sync#u0007` with `expand="parent"`, then fetches that parent's id with `expand="parent"`
- **THEN** the first parent is a segment of `2026-11-03-weekly-sync` whose utterance ids include `2026-11-03-weekly-sync#u0007`, and the second parent is the meeting `2026-11-03-weekly-sync`

#### Scenario: A meeting's segments
- **WHEN** a client fetches `2026-11-03-weekly-sync` with `expand="children"`
- **THEN** `children` are the meeting's segments in order, and their utterance ids together are `#u0001` to `#u0013`

#### Scenario: Error text
- **WHEN** any tool fails on purpose (rejected, timeout, invalid, not found, query error)
- **THEN** the tool raises `mcp.server.mcpserver.exceptions.ToolError` with its message, so the client sees `is_error` true and the message after the SDK's prefix `Error executing tool <name>: `

#### Scenario: Unknown id
- **WHEN** a client fetches `no-such-meeting#u0001`
- **THEN** the result has `is_error` true and an error text containing `not found:`

#### Scenario: Plain fetch
- **WHEN** a client fetches `2026-11-17-incident-retro#u0002` without `expand`
- **THEN** `item` has speaker `Omar`, start time 13 and no embedding, `parent` is null and `children` is empty
