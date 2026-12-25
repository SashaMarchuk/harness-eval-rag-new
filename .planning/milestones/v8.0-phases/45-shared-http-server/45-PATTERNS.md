# Phase 45 shared HTTP server pattern map

Scope comes from [task group 4](../../../openspec/changes/add-enrichment-and-access/tasks.md) and the [MCP](../../../openspec/changes/add-enrichment-and-access/specs/mcp/spec.md), [API](../../../openspec/changes/add-enrichment-and-access/specs/api/spec.md) and [access](../../../openspec/changes/add-enrichment-and-access/specs/access/spec.md) delta specs. New filenames below are suggested. Paths in the tables are relative to the repository root.

## File Classification

| File | Role and flow | Closest tracked analog | Match |
|---|---|---|---|
| `src/mnv/http_server.py` (new) | app factory and middleware, request-response | `src/mnv/mcp_server.py:45` | Partial, existing factory builds the stdio server |
| `src/mnv/mcp_server.py`, `mcp_describe.py`, `mcp_search.py`, `mcp_fetch.py` (same directory) | tool handlers, request-response | Existing tool registrations below | Exact for retrieval |
| `src/mnv/catalog_keys.py` | service, CRUD | Same file, lines 9–27 | Same table and digest format |
| `src/mnv/audit.py` | utility, file I/O | Same file, lines 7–10 | Exact for appending a record |
| `src/mnv/config.py`, `tests/test_config.py` | config and tests, transform | Existing limits parsing and validation in `src/mnv/config.py` | Exact for settings lifecycle |
| `src/mnv/cli.py`, `tests/test_cli_serve.py` | controller and tests, event-driven | Existing serve runner and option tests | Exact for CLI dispatch |
| `tests/test_http_server.py` (new, with synthetic matrix fixture) | integration tests, request-response | `tests/test_mcp_retrieval.py:544` | Partial, existing fixture covers two collections over stdio |
| `README.md`, `tests/test_config_docs.py` | documentation and tests, transform | Configuration table and table verification | Exact |

## Pattern Assignments

- **App and tool registration.** `src/mnv/mcp_server.py:64–66,100–102` constructs the SDK server and calls the three registration functions. SQL registration lives in the single-store branch at lines 74–98. Keep the common registration calls available to both transports. The search registration currently captures `allowed = {ref.collection: ref for ref in stores}` at `src/mnv/mcp_search.py:120`. Resolve that mapping inside the tool invocation for HTTP. Describe iterates its captured stores at `src/mnv/mcp_describe.py:41–43`. Get passes its captured stores to the payload builder at `src/mnv/mcp_fetch.py:278`. Keep stdio's fixed store selection available to the same handlers.
- **Identity and store access.** Reuse `readable_collections(db, user, collections)` at `src/mnv/catalog.py:78–100`. Pass its result through request-local state to the three registrations. The reader pattern is `with closing(open_store_reader(ref.store_dir, guarded=True)) as conn:` at `src/mnv/mcp_fetch.py:248`. The catalog key digest comes from `hashlib.sha256(key.encode("ascii")).hexdigest()` at `src/mnv/catalog_keys.py:11`. Match the existing catalog representation when looking up the caller.
- **Configuration.** Follow the limits dataclass, top-level allowlist, file parser, override dispatch and final validation at `src/mnv/config.py:315,485,621,1009,1094`. Update the README table and its loader comparison in `tests/test_config_docs.py:42` together.
- **CLI.** The runner at `src/mnv/cli.py:705–718` calls `uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port, workers=1, **options)`. The option test at `tests/test_cli_serve.py:23–70` records app creation and server startup separately. Its wildcard-host success case at line 27 is the specific legacy expectation affected by API-001.
- **HTTP tests.** `tests/test_mcp_retrieval.py:544–569` shows the sequence from SDK tool discovery to result assertions, including `description = await _call(client, "describe")`. Adapt it to an in-process HTTP client. Give each matrix collection distinct synthetic content. Record the store paths opened during each call as well as checking returned data.
- **Documentation.** Extend the existing configuration table under `README.md:11` and use the client setup section at line 234 for prose and examples. The current parser for examples lives at `tests/test_config_docs.py:140`.

## Shared Patterns

`src/mnv/audit.py:9–10` opens the audit stream in append mode and emits `stream.write(json.dumps(record) + "\n")`. Reuse this write operation for HTTP and CLI records while retaining their separate field sets. Use the request-local collection selection for both retrieval and audit metadata.

## No Analog Found

The local factory and stdio tests provide no complete example of Streamable HTTP lifespan, bearer middleware or a permission matrix. These are new integration points. The prior phase handoffs are [stdio integration](../43-mcp-tools-on-stdio/43-04-SUMMARY.md) and [catalog keys](../44-catalog-and-admin-commands/44-02-SUMMARY.md).
