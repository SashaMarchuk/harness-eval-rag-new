# Design: MCP retrieval

## Context
Milestone 4 (`add-layered-embeddings`) gives a DuckDB file with three embedded layers and links: utterance -> segment -> meeting. This milestone exposes that store to AI agents over MCP. The question from the owner is whether "the agent writes its own query" is the modern, sound choice. Section A answers it; section B fixes the design.

All package facts were checked on 2026-12-09 at the source named. "Probe" means a script run on macOS, Python 3.11, against the named version.

## A. Assessment: should the MCP client write its own queries?

**Short answer: yes, with a fence.** It is the current mainstream direction for retrieval over structured data. The risks are real, but the server can bound them with mechanical checks.

Evidence for:
- Anthropic's guide "Writing effective tools for agents" (https://www.anthropic.com/engineering/writing-tools-for-agents) says "More tools don't always lead to better outcomes" and recommends "a few thoughtful tools targeting specific high-impact workflows". This cuts both ways: it argues against many narrow tools, but it also prefers workflow tools (its example is `search_contacts` over `list_contacts`) to raw access. That is why this design pairs the SQL tool with two workflow tools, `semantic_search` and `fetch`. The guide also advises bounding tool output with "pagination, range selection, filtering, and/or truncation with sensible default parameter values". Claude Code caps tool responses at 25,000 tokens.
- A schema tool plus a query tool is a common, maintained MCP pattern. The MotherDuck/DuckDB MCP server (https://github.com/motherduckdb/mcp-server-motherduck, MIT, last push 2026-11-14) does this: it connects to a DuckDB file in read-only mode and limits results to 1024 rows and 50,000 characters by default. Its README also warns: "read-only mode alone is not sufficient — it still allows access to the local filesystem, changing DuckDB settings".
- The meeting layers form a small relational schema (ids, times, speakers, dates, links) plus vectors. One SQL statement can filter by date or speaker, join layers, group, and rank by meaning with `embed()`. A fixed tool set would need a new tool for every new question type.
- A fine-tuned model behind the server is the opposite trade. It needs training data the project does not have and retraining as meetings grow, and it hides the retrieval logic from the caller. It is not needed when the caller is already a capable LLM.

Evidence against, and what we do about it:
- **The agent writes bad or expensive SQL.** Mitigation: `describe_schema` with column descriptions and worked examples (MCP-002); clear error messages; `semantic_search` and `fetch` as simple paths (MCP-005, MCP-006).
- **Unbounded queries.** Mitigation: a server-side row cap (100), output cap (20,000 characters) and time limit (5 s), whatever `LIMIT` the agent writes (MCP-004).
- **Writes and escapes.** Mitigation: three independent fences. (1) Statement gate: exactly one statement of type SELECT, using DuckDB's own parser (`extract_statements`). (2) A read-only connection. (3) `enable_external_access=false` plus `lock_configuration=true`.
- **Prompt injection through transcript text.** A transcript can contain "ignore your instructions and …". Read-only does not stop that text from steering the client's next steps with its other tools. Mitigation, partial: tool descriptions mark returned text as untrusted data. The MCP specification also places this duty on the client: "there SHOULD always be a human in the loop with the ability to deny tool invocations" and "clients MUST consider tool annotations to be untrusted unless they come from trusted servers" (https://modelcontextprotocol.io/specification/2025-11-25/server/tools). This risk is not solved by the server, and the README must say so.
- **Cost.** Each agent round trip costs client tokens. Caps keep each response small. The schema answer should be a few thousand characters (an estimate, not measured), so planning costs little.
- **What CI cannot prove.** CI has no LLM, so EVAL-001 measures the retrieval layer (embeddings, layers, ranking), not how well a given agent writes SQL. A real agent-in-the-loop eval needs an API key and is a non-goal here. This is the main gap of this milestone, stated openly.

## B. Decisions

### D1. Official MCP Python SDK, version 2
- Source: https://pypi.org/project/mcp/ — 2.3.0, released 2026-10-02, MIT. GitHub https://github.com/modelcontextprotocol/python-sdk (MIT, last push 2026-12-01).
- Probe facts the build must follow:
  - In v2, `from mcp.server.fastmcp import FastMCP` fails with "FastMCP was renamed to MCPServer". Use `from mcp.server.mcpserver import MCPServer`.
  - Tools: `@server.tool(annotations=ToolAnnotations(read_only_hint=True))` (`mcp.types.ToolAnnotations`; the field is snake_case).
  - Tests: `async with mcp.Client(server) as client:` connects in-process; `await client.list_tools()`, `await client.call_tool(name, args)`. The result has `is_error` and `content`. A tool returning a `dict` gives its JSON as the text of `content[0]`, and `structured_content` is None.
  - Stdio: `from mcp import Client, StdioServerParameters`; `Client(StdioServerParameters(command=..., args=[...]))` round-trips a call (probed).
  - Errors: raise `mcp.server.mcpserver.exceptions.ToolError("rejected: ...")`. The client gets `is_error` true and the text `Error executing tool <name>: rejected: ...`. Any other exception is hidden: the client sees only `Error executing tool <name>`. So the tools catch every expected failure and raise `ToolError`.
  - Arguments that fail the tool's input schema are refused by the SDK before the tool runs, with a pydantic message. So `layer` is typed `str` and `limit` `int`, and the tool checks their values itself and raises `invalid: ...`.
- Pin `mcp>=2.3,<3`.
- Rejected: **fastmcp** (https://pypi.org/project/fastmcp/, 4.2.7, 2026-12-04, Apache-2.0). It is a separate, larger framework. The official SDK is enough for four stdio tools, and it is one dependency fewer to track.

### D2. Query language: read-only DuckDB SQL, not a JSON DSL
- SQL is the language LLMs write best, and DuckDB already parses it. A custom JSON DSL would need its own parser, docs and examples, and agents know it from nowhere.
- `embed(text)` is a Python UDF registered on each connection (`con.create_function("embed", fn, ["VARCHAR"], "FLOAT[256]")`). Probe on duckdb 2.0.1: a query with `array_cosine_similarity(embedding, embed('...'))` works with no extension.
- Probe on duckdb 2.0.1, read-only connection with `enable_external_access=false` and `lock_configuration=true`:
  - Blocked by DuckDB itself: `INSERT`, `ATTACH`, `INSTALL`, `LOAD`, `COPY … TO`, `read_csv('/etc/passwd')`, `glob('/etc/*')`, `SET enable_external_access=true`, `getenv()`, and `SELECT 1; DROP TABLE …` (the DROP fails).
  - **Not blocked** by DuckDB: `CREATE TEMP TABLE t AS SELECT 1` (temp objects live outside the read-only file), `PRAGMA database_list`, `CALL pragma_version()`, `EXPLAIN`, and `SELECT 1; SELECT 2` (runs both).
  - So the statement gate is required, not optional. `con.extract_statements(sql)` returns one object per statement, with `.type.name`. Probe results: `DELETE` -> `DELETE`, `CREATE TEMP TABLE` -> `CREATE`, `PRAGMA` -> `PRAGMA`, `CALL` -> `CALL`, `EXPLAIN` -> `EXPLAIN`, `SET` -> `SET`, `ATTACH` -> `ATTACH`, `INSTALL vss` -> `LOAD`, `SELECT 1; DROP …` -> `SELECT`, `DROP`. Text that does not parse raises `ParserException`; empty text gives no statements; both are rejected. `WITH … SELECT`, `FROM t`, `DESCRIBE t`, `SUMMARIZE t` and `UNION` all report `SELECT` and are allowed (all read-only). No extra SQL parser (sqlglot) is needed.
  - Probe of the full path in one process: write and close; open read-only, apply both settings, register `embed` as `FLOAT[256]`, run a ranking query, close; write again; reopen read-only and see the new row. It works.
- **Time limit:** `con.interrupt()` from a timer thread stops a long DuckDB scan (probe: stopped at 0.5 s). The timeout scenario uses a 10^14-row cross join: in the probe, a 10^12-row join was still running after 8 s, and `count(*)` over `range(10^11)` finished in 5.3 s, too close to the limit to use. It cannot stop a slow Python UDF. In the probe, a 3-second UDF over 20 rows ran for 60 s before the interrupt took effect. Hence the `embed` caps (8 distinct texts, 1,000 characters each, results memoised per query). `embed(text)` over a table column is rejected, which keeps every query bounded.
- One new read-only connection per tool call, closed after the call. A long-lived server then does not hold the file, and `mnv ingest` can write between calls. The MotherDuck server does the same ("ephemeral connections").

### D3. Bounded, agent-friendly output
- Rows: the server fetches at most 101 rows and returns 100 plus `truncated: true`.
- Characters: rows are dropped from the end until the JSON text fits 20,000 characters (about 5,000 tokens, well under the 25,000-token cap above).
- Vectors are replaced by `<vector 256>`, so an agent selecting `*` does not flood its context.
- Error texts carry a fixed word after the SDK prefix (`rejected:`, `timeout:`, `invalid:`, `not found:`, `error:`), so tests and agents can branch on them.

### D4. Simple paths next to SQL
`semantic_search` reuses the SEM-001 ranking, so the command line, MCP and the eval share one code path. `fetch` with `expand` implements small-to-big retrieval: find an utterance, then widen to its segment or meeting by following the stored links.

### D5. The eval: fixed questions, fixed thresholds, measured first
- The 20 questions are in the spec, not chosen by the builder, so a threshold cannot be gamed by picking easy questions. 15 share words with the answer; 5 are paraphrases (16 to 20) that need meaning.
- Corpus: the 3 sample meetings in `data/`, 28 utterances. Existing tests pin `data/` counts (`meetings: 3`, `chunks: 4`), so the corpus is not changed. Utterance-level hit@5 over 28 items is not trivial (random is about 0.18). Meeting-level hit@1 over 3 meetings is close to trivial, so it is reported but not gated.
- Measured with a prototype that follows the LAY and SEM rules exactly (ties by id):

  | Embedder | utterance_hit@5 | segment_hit@3 | meeting_hit@1 |
  |---|---|---|---|
  | `hash` | 0.80 | 0.90 | 0.75 |
  | `model2vec` potion-base-8M | 0.95 | 1.00 | 0.80 |

- Gates sit 2 questions below the measured value: `hash` 0.70 / 0.80 in CI; `model2vec` 0.85 / 0.90 under `pytest -m model`.
- Known limit: 20 questions over 3 meetings is a smoke-level eval. A larger corpus is a natural next milestone.

## Risks
- The MCP SDK v2 API is new (v2 renamed core classes). Pin `<3` and keep the in-process test as the contract test.
- DuckDB may add new statement types. The gate is an allow-list (only `SELECT`), so new types are rejected by default.
- Prompt injection is mitigated only in part (see A).
