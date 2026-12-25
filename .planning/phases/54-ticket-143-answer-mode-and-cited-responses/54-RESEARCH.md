# Phase 54 research

## User Constraints

Use group 1 of `openspec/changes/add-answers-and-evals/tasks.md`. Defer groups 2 and 3. Use the linked deltas in the milestone index and design D1.

## Project Constraints (from AGENTS.md)

Use GSD, retain requirement text in OpenSpec, and cite IDs. Keep tracked paths relative, comments and PRs in English, and changes ticket-specific. Add tests without weakening existing coverage. Use offline fixtures and the hash embedder. Run pytest and Ruff via uv. Page changes require PR media.

## Summary

Use one shared answer function with preselected stores. Reuse ranking, role validation and middleware. The main integration risks are losing retrieval signals, looking up citations outside the prompt, and bypassing request-local access.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| CLI | Client | Backend | Parse arguments and render the shared result |
| HTTP | Backend | Storage | Guard and audit the request before using store references |
| Ranking and claims | Backend | Storage | Keep retrieval metadata through rendering |

## Standard Stack

[VERIFIED: pyproject.toml:6-16,29-45] Existing declarations include `requires-python = ">=3.11"`, `"fastapi>=0.165.2"`, `"jsonschema==4.26.0"`, `"pytest>=8"` and `"ruff>=0.6"`. Use the locked project environment. No package additions or registry checks needed.

## Architecture Patterns

CLI selection or HTTP guard → store references → ranking → context selection → role adapter → claim validation → renderer. Route early exits through the shared result type.

## Don't Hand-Roll

- [VERIFIED: src/mnv/find.py:409-454] Reuse `return merge_hits(hits, limit)` via `find`. It checks store compatibility before embedding.
- [VERIFIED: src/mnv/role_contracts.py:33-70] Reuse the collision-resistant delimiter helper and `reply = chat_role_json(` pattern. The existing classifier returns `return float(reply["p_yes"])`.
- [VERIFIED: src/mnv/http_server.py:119-163] Register the route before `app.mount("/", transport)`. Start from `request.state.stores = tuple(resolve_stores(config, collections=names)) if names else ()` and filter those references locally.

## Common Pitfalls

- [VERIFIED: src/mnv/find.py:186-199] Keep `fused: float`, `vector_score: float` and `keyword_matched: bool` distinct. Test a low vector score with a keyword match. Test repeated IDs across collections before choosing prompt keys.
- [VERIFIED: src/mnv/audit.py:56-71] Check the current `"endpoint": "/mcp" if request.scope["path"] == "/mcp" else "unknown",` mapping. Exercise the new path in audit tests and keep query logging opt-in.
- [VERIFIED: tests/test_http_access.py:79-126] Extend the fixture's `assert scopes == [expected]` and `assert set(opened) <= expected & selected` probes to direct HTTP requests. Inspect provider inputs separately from response bodies.

## Validation Architecture

| IDs | Test seam | Command |
|---|---|---|
| ANS-001, ANS-002, ANS-003, ANS-004, ANS-005 | New answer and CLI tests with scripted replies and call traces | `uv run pytest tests/test*answer*.py -x` |
| ANS-001, MCP-010, ACC-003 | Extend in-process HTTP policy, audit and access fixtures | `uv run pytest tests/test_http*.py -x` |

Run each focused suite after its task. Use `uv run pytest`, `uv run ruff check .` and `openspec validate add-answers-and-evals --strict` at the phase gate. The local probes returned uv 0.13.8 and OpenSpec 1.16.0.

## Security Domain

For authentication, session and access controls, exercise the existing middleware with each principal. For input validation, test hostile delimiters, malformed provider output and unknown references. Keep credentials out of logs and error bodies. Reuse existing key handling.

## Sources

Local sources cited above, AGENTS.md and the active change's proposal, design and group 1 deltas. High confidence in existing integration points. No unresolved design decisions identified.
