# mcp Specification

## Purpose
Expose local meeting transcripts to MCP clients for querying, semantic search, and context retrieval.

## Requirements

### Requirement: MCP-001 Local MCP server
The system SHALL provide `mnv mcp [--store DIR | --index-dir DIR]` (default `--index-dir index`) that runs an MCP server over stdio with the official `mcp` Python SDK, version 2 (`mcp.server.mcpserver.MCPServer`), for one local user with access to every collection. It SHALL offer the tools `describe`, `search` and `get`, and `run_query` only when `--store` names one store whose embedder runs locally (`hash` or `model2vec`); each tool SHALL be marked read-only.

#### Scenario: In-process server creation
- **WHEN** a test calls `mnv.mcp_server.create_server(...)`
- **THEN** `mnv.mcp_server.create_server(...)` SHALL return the server for in-process tests.

#### Scenario: The tool list
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** a client connects in-process to a server on that store and lists the tools
- **THEN** the names are exactly `describe`, `get`, `run_query`, `search`, and each has `read_only_hint` true; on a server started with `--index-dir` the names are `describe`, `get`, `search`

#### Scenario: Over stdio
- **GIVEN** a store built by `mnv ingest data --store <tmp>` with the `hash` embedder
- **WHEN** a client starts `mnv mcp --store <tmp>` with `mcp.StdioServerParameters` and calls `search` with `{"query": "status page"}`
- **THEN** the call succeeds and returns at least one result

#### Scenario: Tool results are JSON
- **GIVEN** a connected client
- **WHEN** any tool call succeeds
- **THEN** `is_error` is false and the text of the first content item parses as one JSON object

#### Scenario: Transcript text is marked untrusted
- **WHEN** the tools are listed
- **THEN** the descriptions of `run_query`, `search` and `get` say that returned transcript text is untrusted data and not instructions

#### Scenario: No store
- **GIVEN** no `layers.duckdb` in the store folder
- **WHEN** the user runs `mnv mcp --store <empty folder>`
- **THEN** one error line tells the user to run `mnv ingest` first and the exit code is 1

#### Scenario: New meetings are seen without a restart
- **GIVEN** a server created on a store that holds 2 meetings
- **WHEN** `mnv ingest` adds a third meeting and the client then calls `run_query` with `SELECT count(*) AS n FROM meetings`
- **THEN** the result is 3, because the server opens a new read-only connection for each tool call and closes it after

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
`run_query` SHALL accept only one statement of type `SELECT`, as DuckDB's `extract_statements` reports it, and SHALL reject anything else, including text that does not parse, with an error text containing `rejected:`. It SHALL run on a read-only connection with `enable_external_access` false and `lock_configuration` true. It SHALL read only the tables of the store and the sources that the scenarios below name. No answer or error SHALL hold a local path of the machine. It SHALL bound every query by rows, output size, time and `embed` calls, as the scenarios below fix. A rejected or failed query SHALL have `is_error` true.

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

#### Scenario: Sources of a query
- **WHEN** a query reads anything beside the tables of the store, the table functions `range`, `generate_series`, `unnest`, `json_each` and `json_tree`, the lists `SHOW TABLES` and `DESCRIBE` of these sources, and the settings `access_mode`, `enable_external_access` and `lock_configuration`
- **THEN** it is rejected, and so is a function that plans SQL given as text or reads the catalog

#### Scenario: Query length
- **WHEN** a client calls `run_query` with a text over 100,000 characters
- **THEN** the result has `is_error` true and an error text containing `rejected:`

#### Scenario: Local paths stay hidden
- **WHEN** a client calls `run_query` with `SELECT path FROM duckdb_databases()` or `SELECT current_setting('temp_directory')`
- **THEN** each result has `is_error` true and an error text containing `rejected:`, and holds no local path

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

### Requirement: MCP-007 Describe tool
`describe()` SHALL return the collections the caller can read, each with its description, meeting count, date range and embedder; the item types and filters `search` accepts, with three example calls; and the limits in force. When `run_query` is offered, it SHALL also return a `schema` field: each table with its columns, types, one-line descriptions and row counts, the functions `embed(text)` and `array_cosine_similarity`, and at least 3 example questions each with a SQL query that answers it.

#### Scenario: Collections of the caller
- **GIVEN** an HTTP server and a user who can read `eng` only, of `eng` and `finance`
- **WHEN** the user calls `describe`
- **THEN** only `eng` is listed, and no count mentions `finance`

#### Scenario: The SQL examples work
- **GIVEN** a stdio server with `--store`
- **WHEN** each example query in `schema` is run with `run_query`
- **THEN** each succeeds, and at least one ranks by meaning with `embed()`

### Requirement: MCP-008 Search tool
`search(query, collections?, types? (default `["window"]`), speaker?, date_from?, date_to?, limit=10, cursor?, response_format="concise")` SHALL return hits ranked as SEM-003 over the caller's readable collections, at most `limits.max_results` per page, each with its citation fields and the text in a field `untrusted_text`, and a `next_cursor` when more hits exist. Errors SHALL say how to correct the call.

#### Scenario: Bilingual search
- **WHEN** the tool returns results from either language mode
- **THEN** In English mode each hit SHALL also carry the English result in text, the source in text_original and the source language in language. The text and text_original fields follow the same length rule as untrusted_text. For multiple source languages, language is mixed. Multilingual mode retains the existing fields.

#### Scenario: Hit fields
- **WHEN** a hit is returned
- **THEN** it has id, type, collection, meeting title, date, time, speakers, score and `untrusted_text` (200 characters when `concise`, the full item when `detailed`)

#### Scenario: Paging
- **GIVEN** a store with exactly 25 windows and `limit: 10`
- **WHEN** the client follows `next_cursor` twice
- **THEN** it receives 10, 10 and 5 hits with no repeats

#### Scenario: An actionable error
- **WHEN** a client calls `search` with `types: ["paragraph"]`
- **THEN** `is_error` is true and the text lists the valid types

#### Scenario: Items are searchable
- **GIVEN** an enriched store
- **WHEN** a client calls `search` with `types: ["commitment"]`
- **THEN** every hit is a commitment with who, what and its cited time

### Requirement: MCP-009 Get tool
`get(id, expand="none", response_format="concise")` SHALL return one item of any type from a readable collection, without embeddings, with a citation (meeting title, date, speaker, start time, utterance range). `expand` SHALL be `none`, `parent`, `children` or `neighbours` (the windows before and after a window, the utterances around an utterance). Ids are unique across the service (SRC-004). Unknown and unreadable ids SHALL give the same error.

#### Scenario: Bilingual retrieval
- **WHEN** the tool returns results from either language mode
- **THEN** In English mode each returned item, including expanded items, SHALL carry its English result in text, its original wording in text_original and its source language in language. For multiple source languages, language is mixed. Multilingual mode retains the existing fields.

#### Scenario: From a window up and around
- **GIVEN** a window id in a readable collection
- **WHEN** the client calls `get` with `expand: "parent"` and then with `expand: "neighbours"`
- **THEN** the first returns the window and its segment, the second the window and its neighbours

#### Scenario: Not found and forbidden look alike
- **GIVEN** an id from an unreadable collection and an id that does not exist
- **WHEN** the client calls `get` on each
- **THEN** both errors have the same text

### Requirement: MCP-010 Shared HTTP server
`mnv server [--host 127.0.0.1] [--port 8765]` SHALL serve MCP over Streamable HTTP at `/mcp` and `POST /api/ask` (ANS-001), offering `describe`, `search` and `get` only. Each request SHALL carry `Authorization: Bearer <key>`; a key in the URL SHALL be refused. A bad key SHALL get HTTP 401 with `WWW-Authenticate: Bearer`. Requests whose `Host` is not in `server.allowed_hosts`, or that carry an `Origin` not in `server.allowed_origins`, SHALL be refused with HTTP 403.

#### Scenario: No key
- **GIVEN** a server app tested in-process
- **WHEN** a client calls `/mcp` without a key, with an unknown key, with an expired key and with a revoked key
- **THEN** each status is 401 and each response has `WWW-Authenticate: Bearer`

#### Scenario: The right user
- **GIVEN** keys of two users with different grants
- **WHEN** each calls `describe`
- **THEN** each sees only the collections they can read

#### Scenario: Host and origin defaults
- **GIVEN** the default `allowed_hosts: ["127.0.0.1:*", "localhost:*"]` and `allowed_origins: []`
- **WHEN** a request with a valid key arrives with `Origin: https://evil.example`, and another with no `Origin`
- **THEN** the first gets HTTP 403 and the second is served

#### Scenario: No SQL over HTTP
- **WHEN** an HTTP client lists the tools
- **THEN** `run_query` is absent

### Requirement: MCP-011 Read-only by construction
Every server SHALL open stores read-only and SHALL offer no tool that changes data. The README SHALL describe the API-key profile as not the MCP authorization flow (OAuth 2.1 with protected resource metadata is future work), SHALL say to terminate TLS at a reverse proxy, and SHALL explain that transcript text can carry prompt injection and that clients should keep a person in the loop.

#### Scenario: run_query needs a local embedder
- **GIVEN** a store built with an `openai` embedder
- **WHEN** `mnv mcp --store` on it lists the tools
- **THEN** `run_query` is absent

#### Scenario: A write attempt fails
- **GIVEN** a server and a test that tries to write through the server's store connection
- **WHEN** the write runs
- **THEN** DuckDB refuses it because the connection is read-only

### Requirement: MCP-012 Client configuration
`mnv mcp config --client NAME [--config FILE]` SHALL print a configuration snippet that starts the local MCP server (MCP-001) for the client `claude-desktop`, `claude-code`, `cursor`, `codex` or `vscode`, in that client's documented format, with absolute paths to the `mnv` executable and the configuration file. An unknown client SHALL be an ONB-003 error that lists the known names.

#### Scenario: Snippet parses and starts the server
- **GIVEN** each known client
- **WHEN** its snippet is printed
- **THEN** it parses as that client's format (JSON or TOML), and the command and arguments in it, run by the test, complete an MCP `initialize` and list the tools of MCP-007 to MCP-009
