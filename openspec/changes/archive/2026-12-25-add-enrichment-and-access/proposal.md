# Add enrichment, shared access and MCP tools (milestone 8)

## Why
After milestone 7 a team can index its meetings, but the questions people ask most are about structure the raw text does not expose: what was decided, who committed to what, and the exact words someone used. A team also needs one shared server where each person sees only the collections they may read, used by agents through a small MCP tool set.

## What changes
- Enrichment with the `summarize` role: segment titles and summaries, a meeting summary, and extracted decisions, commitments and quotes, each checked against the transcript before it is stored; cached, budgeted and resumable (ENR-001 to ENR-005).
- Access control: users with two roles (admin, reader), optional teams, read grants that make a collection private, shared with a team or public, hashed API keys and an audit log; the readable set is applied on every server path (ACC-001 to ACC-006).
- One small MCP tool set everywhere: `describe`, `search` and `get`, plus `run_query` only on the local single-user stdio server; a shared Streamable HTTP server with API keys (MCP-001 modified; MCP-002, MCP-005, MCP-006 removed; MCP-007 to MCP-011 added).
- The old `mnv serve` page and API stay a local single-user tool, bound to a loopback address (API-001 modified).

## Impact
- New modules and tests. No new web dependency: the HTTP server uses the FastAPI and uvicorn already in the project, with the MCP Streamable HTTP app mounted.
- New files: `<data_dir>/catalog.sqlite` (users, teams, grants, keys) and `<data_dir>/audit.jsonl` (rotated by the host; the README shows a logrotate example).
- Stores gain `segment_notes`, `meeting_notes` and `items`; enriching a meeting re-embeds its windows with the segment title in the header (LAY-005).
- README: the access model, connecting clients to stdio and to `/mcp` with a key, the API-key profile and its limits, TLS at a reverse proxy, and prompt injection.

## Non-goals
- No OAuth 2.1 or OpenID Connect for MCP: API keys only, documented as not the MCP authorization flow.
- No agent-written SQL over HTTP: `run_query` stays on the local stdio server for one user.
- No write path over HTTP: ingest, routing and enrichment are admin commands on the host.
- No per-meeting or per-passage permissions: access is decided per collection.
