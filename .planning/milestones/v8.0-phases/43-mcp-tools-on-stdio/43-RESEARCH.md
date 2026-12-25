# Phase 43 research — MCP tools on stdio

## User Constraints

Use OpenSpec task group 2 for scope. The phase has no separate context document. [VERIFIED: openspec/changes/add-enrichment-and-access/tasks.md:8-11 and phase initialization]

<canonical_refs>

- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/mcp/spec.md

</canonical_refs>

## Summary

Extend the existing SDK factory and hybrid ranker. The old search and fetch payloads alone cannot deliver the new interface. Concentrate implementation and review on enriched item ranking, page boundaries, and citation lookup. [VERIFIED: src/mnv/find.py:26-72,242-244,339-384 and src/mnv/mcp_fetch.py:10-18]

## Architectural Responsibility Map

| Concern | Owner | Recommendation and evidence |
|---|---|---|
| Startup and exposure | CLI and server factory | Keep the store argument compatible with in-process callers. Distinguish explicit single-store mode from collection-index mode before registering tools. Inspect stored embedder metadata without loading weights. [VERIFIED: src/mnv/cli.py:285-286,462-471 and src/mnv/mcp_server.py:34-50] |
| Collection resolution | Application | Pass a sequence of resolved store references to retrieval functions. Reuse `resolve_stores`. An empty supplied scope must stay empty because the existing resolver treats a falsy selection as all configured collections. [VERIFIED: src/mnv/find.py:127-157] |
| Description and schema | Store reader | Reuse `schema_catalogue`. Extend the description map for enrichment tables. Its loop visits only known tables that actually exist. Exercise the advertised SQL examples through the server. [VERIFIED: src/mnv/mcp_query.py:119-161] |
| Ranking and presentation | Retrieval and MCP adapter | Keep filtering and ranking in the retrieval layer. Build wire citations and page metadata in the adapter. Preserve the ranker's documented order, “Fused score descending, then collection name, then id”. [VERIFIED: src/mnv/find.py:242-244,281-303,339-384] |
| Expansion | Store reader | Use explicit projections and parent relations. Restrict each neighbour query to its meeting and order by position. Resolve citation times from source utterances. [VERIFIED: src/mnv/mcp_fetch.py:12-27,44-67 and src/mnv/store.py:93-154] |

## Phase Requirements

| OpenSpec IDs | Planning evidence |
|---|---|
| MCP-001, MCP-011 | Startup, factory and security tests below |
| MCP-002, MCP-007 | Schema reuse and migration of SDK client calls |
| MCP-005, MCP-008 | Ranker, pagination and enriched item projections |
| MCP-006, MCP-009 | Expansion, citation joins and client migration |

Scope source: [VERIFIED: openspec/changes/add-enrichment-and-access/tasks.md:8-11].

## Standard Stack

Use the existing lockfile. It records MCP SDK `version = "2.3.0"`, DuckDB `version = "2.0.1"`, and pytest `version = "9.2.0"`. No package installation beyond the existing lock is proposed. [VERIFIED: uv.lock:401-402,1009-1010,1713-1714]

## Architecture Patterns

    stdio client → SDK tool → resolved store references → guarded read-only connections
                             → metadata / hybrid ranking / item lookup → JSON object
    single eligible store → existing local query handler → bounded JSON response

Use a fresh connection per call. The low-level opener explicitly sets `read_only=True`. The search opener checks store format before returning a connection. [VERIFIED: src/mnv/store.py:73-79 and src/mnv/find.py:306-336]

## Don't Hand-Roll

Reuse SDK registration, the guarded SQL executor, the store embedder identity checks, and reciprocal rank fusion. The existing factory already imports `MCPServer`, `ToolError`, and `ToolAnnotations`. Keep its error redaction and deadline behavior. [VERIFIED: src/mnv/mcp_server.py:10-24,40-44,67-84 and src/mnv/find.py:197-219,353-384]

## Common Pitfalls

- **Enriched rows need two ranking signals.** The ranker labels `UNBUILT_TYPES = ("decision", "commitment", "quote")`. The publisher creates the optional item table and inserts vectors, fields and citation positions. It does not write keyword statistics for these rows. Plan a keyword-scoring path that also works on stores enriched before this phase. Test a keyword-sensitive ranking case in addition to checking the returned type. [VERIFIED: src/mnv/find.py:26-33,74-107 and src/mnv/enrich_store.py:180-206]
- **Fetch and search use different citation data.** The original fetch map covers three layers. Windows refer to utterance identifiers, while extracted items store `first_utterance INTEGER NOT NULL, last_utterance INTEGER NOT NULL`. Join those positions within their meeting. Test first and last neighbours, repeated timestamps and an unenriched store. [VERIFIED: src/mnv/mcp_fetch.py:12-18,37-67, src/mnv/mcp_query.py:40-71 and src/mnv/enrich_store.py:183-190]
- **Clipping the result set too early hides later pages.** The merge currently returns `sorted(hits, key=lambda hit: (-hit.fused, hit.collection, hit.item_id))[:limit]`. Rank enough results to satisfy the cursor offset and one additional hit before choosing the next cursor. Apply the configured cap to the returned page. [VERIFIED: src/mnv/find.py:242-244]

## Code Examples

The existing projection and query pattern binds item identifiers as data and closes connections after use. Follow `cursor = conn.execute(_LOOKUPS[layer], [item_id])` and `with closing(open_store_reader(store_dir, guarded=guarded)) as conn:`. [VERIFIED: src/mnv/mcp_fetch.py:21-26,44-49]

## Runtime State Inventory

| Category | Planning action |
|---|---|
| Stored data | Support both optional enrichment tables and old stores. Test read access without a mandatory rebuild. [VERIFIED: src/mnv/enrich_store.py:180-206] |
| Live service configuration | Consumers using the retired tool names must migrate their calls. External client inventories were unavailable. [CITED: openspec/changes/add-enrichment-and-access/specs/mcp/spec.md, Removed Requirements] |
| OS registration | No OS-level change is proposed. The entry point starts the SDK directly. [VERIFIED: src/mnv/cli.py:462-471] |
| Secrets and environment variables | Pass the existing configured embedding role through ranking and retain credential redaction. [VERIFIED: src/mnv/mcp_server.py:34-44,90-98] |
| Build artifacts | Test the installed CLI subprocess as well as the factory, following the existing stdio test. [VERIFIED: tests/test_mcp_server.py:94-119] |

## Project Constraints (from AGENTS.md)

Use the repository install, test and lint commands. Keep production model selection and the pinned model revision. Run tests offline with deterministic embeddings and cached weights only for explicit model tests. Include tests with every change, preserve regression coverage, and stay within the ticket. Use portable paths in tracked files and English for PRs and code comments. Include PR media for page changes. Keep requirement text in OpenSpec and use its existing IDs. Follow GSD for implementation, link proposal, design and delta specs in planning, and archive after merge. [VERIFIED: AGENTS.md:7-29]

## Security Domain

Focus on input validation, bounded responses and read-only store access. Bind identifiers and filter values, keep transcript text separate from control messages, and preserve the guarded query handler. Test only through its intended application interface. Authentication and session grants belong to the later HTTP task group. [VERIFIED: src/mnv/store.py:73-79, src/mnv/mcp_server.py:23-24,67-84 and openspec/changes/add-enrichment-and-access/tasks.md:8-20]

## Validation Architecture

Use the existing pytest SDK helpers for both subprocess and in-process calls. They check the first text block as JSON and already exercise ingest between calls and overlapping readers. [VERIFIED: tests/test_mcp_server.py:58-101,193-221,276-290]

| Requirement coverage | Regression cases to plan | Focused command |
|---|---|---|
| MCP-001, MCP-002, MCP-011 | Factory and subprocess tool sets for both modes, remote metadata fixture, tool annotations, read-only connection, live ingest, JSON and absence of retired tools | `uv run pytest tests/test_mcp_server.py` |
| MCP-007 | Collection metadata, optional enriched tables, runnable examples, schema omission by mode | `uv run pytest tests/test_mcp_server.py tests/test_mcp_query.py` |
| MCP-005, MCP-008 | Filtered rank parity, collection scope, enriched keywords and vectors, fixed 25-window page fixture, valid final cursor behavior, invalid inputs, concise and detailed output | `uv run pytest tests/test_mcp_retrieval.py` |
| MCP-006, MCP-009 | All supported item lookups, ordered neighbours and hierarchy, persisted citation range, no embeddings, unknown ID | `uv run pytest tests/test_mcp_retrieval.py tests/test_mcp_fetch_payload.py` |

Migrate old wire assertions alongside each replacement. Retain still-applicable helper and query tests. Use `uv run pytest` and `uv run ruff check .` at the phase gate. [VERIFIED: AGENTS.md:7-17 and tests/test_mcp_server.py:146-209]

**Environment and confidence.** The local runner reports `uv 0.13.8`. Research used the checked-out sources and lockfile. Runtime results belong to execution. Confidence is high for the existing code paths. Cursor representation and the approach to keyword scores on existing enriched stores remain implementation choices.
