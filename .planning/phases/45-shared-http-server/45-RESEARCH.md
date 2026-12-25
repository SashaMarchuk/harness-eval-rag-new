# Phase 45 — Shared HTTP server research

## User Constraints

Use the active OpenSpec change and task group 4 as the scope. The roadmap assigns MCP-010, API-001 and ACC-003 directly and lists the HTTP carryovers. [VERIFIED: .planning/ROADMAP.md:100-110]

## Summary

Build the shared service as a separate FastAPI app. Keep the local web app and stdio entry point. Share the three existing tool implementations by supplying the store scope at call time. This avoids registration-time access decisions. [VERIFIED: src/mnv/cli.py:464-467,705-717; src/mnv/mcp_server.py:45-76,100-102; openspec/changes/add-enrichment-and-access/design.md:14-25]

## Architectural Responsibility Map

| Owner | Planning decision | Evidence |
|---|---|---|
| HTTP app | Enforce host, origin and bearer checks before SDK dispatch. Put the verified identity and immutable store scope on the individual request. Finalize audit metadata after dispatch, including failures before tool execution. | [VERIFIED: openspec/changes/add-enrichment-and-access/design.md:14-25; src/mnv/audit.py:7-10] |
| Catalog | Resolve the validated key, active user and grants under one short transaction. Update last use and release the database before querying stores. | [VERIFIED: src/mnv/catalog.py:37-58,78-100; src/mnv/catalog_keys.py:9-27] |
| Tool handlers | Apply the same request scope to discovery, search and expansion. Keep standard input/output callers on their existing fixed scope. | [VERIFIED: src/mnv/mcp_describe.py:20-48; src/mnv/mcp_search.py:118-169; src/mnv/mcp_fetch.py:245-281] |

## Standard Stack

Use the locked versions: FastAPI `0.165.2`, MCP Python SDK `2.3.0`, Uvicorn `0.55.0` and pytest `9.2.0`. No package installation change is needed. [VERIFIED: uv.lock:423-424,1009-1010,1713-1714,2300-2301; openspec/changes/add-enrichment-and-access/proposal.md:13]

## Architecture Patterns

Use the SDK app's native route. Mount the transport at the root of the dedicated parent app and enter the session manager lifespan from the parent. Bind the session owner to the authenticated principal and derive grants again at each HTTP request. Read the request attached to the tool invocation, since the session task can outlive the initiating HTTP request. [VERIFIED: locally cached MCP 2.3.0, mcp/server/mcpserver/server.py:314-323,1288-1313; mcp/server/streamable_http.py:247-255; mcp/server/streamable_http_manager.py:262-295,308-325; mcp/server/mcpserver/context.py:295-296]

## Code Examples

Use the following SDK calls in this order (parent lifespan shown schematically). [VERIFIED: locally cached MCP 2.3.0, mcp/server/mcpserver/server.py:314-323,1288-1313]

```python
transport = server.streamable_http_app(streamable_http_path="/mcp")
# Inside the parent app's lifespan:
async with server.session_manager.run():
    yield
```

## Don't Hand-Roll

Reuse `readable_collections`, the guarded store readers, and the SDK's Streamable HTTP framing. Reuse the configuration loader's file validation, environment overrides and final validation stages. Extend the existing configuration table test alongside the loader. [VERIFIED: src/mnv/catalog.py:78-100; src/mnv/mcp_fetch.py:245-260; src/mnv/config.py:621-633,1009-1015,1094-1109; tests/test_config_docs.py:43-56]

## Common Pitfalls

- An empty iterable passed to `resolve_stores` takes the `else` branch, which selects every configured collection. Return an empty list before calling it. Construct store references only after resolving access. [VERIFIED: src/mnv/find.py:130-160]
- Search computes `allowed` during tool registration. Move that computation inside the call for HTTP. Never mutate shared registration state between requests. Compare concurrent calls with disjoint grants. [VERIFIED: src/mnv/mcp_search.py:118-127,156-169]
- The local CLI test currently accepts `(["serve", "--host", "0.0.0.0", "--port", "9001"], ("0.0.0.0", 9001))`. Replace that obsolete expectation with the specified refusal, and preserve independent positive tests for host, port and worker forwarding. [VERIFIED: tests/test_cli_serve.py:23-32,60-70; openspec/changes/add-enrichment-and-access/specs/api/spec.md:9-12]
- The existing audit writer records CLI changes only. Keep the raw URL query out of Uvicorn access logs as well as audit output. Measure truncation on the delivered MCP representation and inspect both text and structured content. [VERIFIED: src/mnv/audit.py:7-10; tests/test_cli_serve.py:101-135; openspec/changes/add-enrichment-and-access/specs/access/spec.md (ACC-005, ACC-006)]

## Validation Architecture

| Coverage | Offline evidence to collect |
|---|---|
| MCP-010, ACC-004, ACC-005 | In-process initialize, list and call. Check exact responses, denied audit lines, absence of raw key material, and session ownership with a second principal. |
| ACC-002, ACC-003, MCP-007, MCP-009, MCP-011 | Use the permission matrix with distinct markers in real hash-backed stores. Trace every store open. Compare unknown and unreadable ID errors. Change grants using the admin CLI between calls in one session. |
| ACC-006 | Exercise bootstrap, small response budgets for every tool, deadlines and independent per-key rate limits. Use a controlled clock or blocking fake for deterministic bounds. |
| API-001, CFG-001 | Extend CLI cases for loopback and rejected hosts. Compare the README table to actual loader defaults. Review all task-group documentation items. |

Source mapping: [VERIFIED: .planning/ROADMAP.md:100-110; openspec/changes/add-enrichment-and-access/tasks.md:13-20; tests/test_cli_serve.py:23-70; tests/test_config_docs.py:43-65]. Run focused tests with `uv run pytest -k 'http or cli_serve or config_docs'`, then `uv run pytest` and `uv run ruff check .`. This research did not execute implementation tests.

## Security Domain

Review bearer authentication, session ownership, scope isolation, header validation and audit redaction at the public HTTP boundary. Verify that an unauthenticated request cannot reach any collection route through the local web app on the shared listener. [VERIFIED: openspec/changes/add-enrichment-and-access/design.md:14-25; src/mnv/cli.py:705-717]

## Project Constraints (from AGENTS.md)

Use the offline hash embedder for tests. Keep production's pinned local model. Test each change without weakening coverage. Stay within the ticket. Use English and portable paths. Attach PR media when changing the user-facing page or its serving module. Use OpenSpec for requirement text and GSD for implementation. Archive the change after the milestone PR merges. [VERIFIED: AGENTS.md:7-28]

<canonical_refs>

- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/mcp/spec.md
- openspec/changes/add-enrichment-and-access/specs/api/spec.md
- openspec/changes/add-enrichment-and-access/specs/access/spec.md
- openspec/specs/providers/spec.md (CFG-001)

</canonical_refs>
