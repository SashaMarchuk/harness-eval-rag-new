# Add enrichment, shared access, answers and per-stage evals (milestone 7)

## Why
After milestone 6 a team can index its meetings, but the questions people ask most are about structure the raw text does not expose: what was decided, who committed to what, and the exact words someone used. A team also needs one shared server where each person sees only the collections they may read, two ways to use it (agents through MCP, people through direct answers with citations), and a way to measure and improve quality on its own data instead of trusting defaults.

## What changes
- Enrichment with the `summarize` role: segment titles and summaries, a meeting summary, and extracted decisions, commitments and quotes, each validated against the transcript before it is stored; cached, budgeted and resumable (ENR-001 to ENR-005).
- Access control: users, optional teams, collections, read and write grants, admin users, hashed API keys and an audit log; the readable collection set is applied on every path (ACC-001 to ACC-006).
- One small MCP tool set everywhere: `describe`, `search` and `get`, plus `run_query` only on the local single-user stdio server; a shared Streamable HTTP server with API keys (MCP-001 modified; MCP-002, MCP-005, MCP-006 removed; MCP-007 to MCP-011 added).
- Answer mode: `mnv ask` and `POST /api/ask` retrieve with the caller's access, optionally rerank, answer as cited claims, check each claim's support with the `classify` role, and abstain when the meetings do not hold the answer (ANS-001 to ANS-005).
- Per-stage evals on a team's own gold files: retrieval, answer, summary and extraction, with comparison of two configurations and recorded judge outputs for CI (EVAL-002 to EVAL-007).

## Impact
- New modules and tests under `src/mnv/` and `tests/`. No new web dependency: the HTTP server uses the FastAPI and uvicorn already in the project, with the MCP Streamable HTTP app mounted.
- New files: `<data_dir>/catalog.duckdb` (users, teams, grants, keys) and `<data_dir>/audit.jsonl`.
- Stores gain enrichment tables; enriching a meeting re-embeds its windows with the segment title in the header (LAY-005).
- README: the two modes, the access model, the API-key profile of MCP and its limits, and the eval workflow.

## Non-goals
- No OAuth 2.1 or OpenID Connect for MCP: API keys only, documented as not the MCP authorization flow. OAuth comes later.
- No agent-written SQL over HTTP: `run_query` stays on the local stdio server for one user.
- No web user interface for answers, and no chat history.
- No per-meeting or per-passage permissions: access is decided per collection.
- No automatic gold-set generation; a team writes or reviews its own gold files.
