# Design: enrichment, shared access and MCP

## Context
Builds on milestones 6 and 7 (providers, readers, collections, windows, hybrid search) and milestone 5 (local MCP server). Everything stays testable offline with fake providers, recorded JSON and in-process HTTP tests. Facts were checked at the source on 2026-12-09.

## D1. Enrichment: one structured pass, validated against the transcript
- Anthropic's Contextual Retrieval shows that a short generated context per chunk improves retrieval; generating one per window is too expensive for long meetings, so the segment title and summary are generated once per segment and reused as the header of every window inside it (LAY-005). This trade is not benchmarked by any source; EVAL-003 lets a team measure it.
- Proposition-style items (Dense X Retrieval, arXiv 2312.06648) are used only for decisions, commitments and quotes, where a short self-contained statement with a speaker and a turn range is what people ask for.
- LLM output is untrusted. Every item cites an utterance range; quotes must be verbatim substrings of the cited text; a person named must occur in the meeting. Items that fail are dropped and counted, which is also the faithfulness signal for evals.
- Long meetings: extraction runs per segment and merges, so no request depends on a model's context size. Segment text is sent as numbered lines, so the model can cite positions that the code then checks.
- Relative due dates ("by Friday", in any language) are resolved by the model, which sees the meeting date; the code keeps a due date only when it is a valid date not before the meeting.
- Cost: results are cached by a hash of the input text, prompt version, schema version and model; only changed meetings are processed. Limits are counted in calls and tokens, not money, because providers report tokens and prices differ.

## D2. Access: grants only, union of grants, per collection
- Open WebUI replaced a stored visibility field with a flat grant table (user, group or anyone). Onyx applies access as the union of a user's grants, pushed into every index query. We copy both ideas: no visibility enum (a private collection has grants to one user, a team collection a grant to a team, a public one a grant to `anyone`), two roles (admin and reader, through one `is_admin` flag), and access decided at the collection, never per passage. Grants give read only: ingest, routing, review and enrichment are commands on the host, which carry no user identity, so they are admin actions; the server has no write path.
- Per-collection store files (milestone 7) make isolation structural: a request opens only the stores the caller may read.
- API keys: SHA-256 of a high-entropy key is enough (Onyx, Open WebUI); show once; store a display hint (prefix and last four characters), expiry, last use and revocation. RAGFlow stores tokens in plain text; we do not.
- The catalog is SQLite in WAL mode (milestone 7, D2), so `mnv keys revoke` works while the server runs and takes effect on the next request.
- Audit: our own fields (Onyx keeps its audit log in its non-MIT `ee/` folder, not read or copied).

## D3. MCP: three tools, API keys, no SQL over HTTP
- Anthropic, "Writing effective tools for agents": few consolidated tools, `response_format` with concise and detailed output, pagination and truncation with sensible defaults, meaningful names next to ids, actionable errors. RAGFlow ships three MCP tools; Onyx ships search tools plus resources. `describe`, `search`, `get` cover list, retrieve and expand.
- Agent-written SQL (`run_query`) stays local: DuckDB's security guide calls its settings defence in depth and says real sandboxing needs processes or containers; transcripts are untrusted text that can steer an agent, so SQL over HTTP for many users is out of scope.
- MCP authorization is optional in the specification; a server that implements it over HTTP must serve OAuth Protected Resource Metadata (RFC 9728) and validate token audiences. Static API keys are therefore a documented "API-key profile", not the specification's flow. The Python SDK v2 offers `token_verifier` with `AuthSettings`, but `AuthSettings.issuer_url` is mandatory, so the server uses its own small bearer-key middleware and keeps the SDK auth stack for the later OAuth work. The caller's identity reaches the tools through the request context.
- Tool annotations (`readOnlyHint`) are hints; read-only is enforced by opening stores read-only.

