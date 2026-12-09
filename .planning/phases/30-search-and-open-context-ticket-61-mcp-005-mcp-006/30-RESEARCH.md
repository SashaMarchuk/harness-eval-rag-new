# Phase 30 research — Search and open context

## User Constraints

Use ticket 61 as the scope and phase 27 as its integration dependency. The roadmap records `**Requirements**: MCP-005, MCP-006` and `**Depends on:** Phase 27`. [VERIFIED: .planning/ROADMAP.md:78-83]

<canonical_refs>

- [Proposal](../../../openspec/changes/add-mcp-retrieval/proposal.md)
- [Design, especially D1, D2 and D4](../../../openspec/changes/add-mcp-retrieval/design.md)
- [MCP delta](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md)
- [Retrieval evaluation delta, adjacent ticket](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md)
- [SEM-001](../../../openspec/specs/semantic-search/spec.md#requirement-sem-001-semantic-search-across-layers)

</canonical_refs>

## Summary

Extend the existing Python ranking function with an optional meeting filter and the metadata needed to serialize a hit. Keep its existing four-argument call usable. The CLI calls `semantic_search(args.store, args.query, args.layer, args.limit)` and handles its own display formatting. The ranker already uses `float(np.dot(vector, query_vector))` and `hits.sort(key=lambda hit: (-hit.score, hit.item_id))`. [VERIFIED: src/mnv/cli.py:128-154] [VERIFIED: src/mnv/semantic.py:31-51]

For fetch, query the three primary keys with bound parameters, load the requested relationship on the same read-only connection, and serialize plain rows. Use the stored lists as the ordering authority. The segment builder collects `[u.utterance_id for u in members]` after sorting input by start time. A sort on utterance position alone can silently reorder a transcript. [VERIFIED: src/mnv/layers.py:89-96] [VERIFIED: src/mnv/layers.py:103-130] [VERIFIED: src/mnv/store.py:30-65]

## Architectural Responsibility Map

| Capability | Owner | Implementation evidence |
|---|---|---|
| Ranking and candidate selection | Shared semantic module | `return hits[:limit]` follows one global sort. Apply the meeting predicate before this point for every participating layer. [VERIFIED: src/mnv/semantic.py:44-51] |
| Transcript relationships | DuckDB and local retrieval code | `segment_ids VARCHAR[] NOT NULL`, `utterance_ids VARCHAR[] NOT NULL` and `segment_id VARCHAR NOT NULL` encode the graph. [VERIFIED: src/mnv/store.py:33-64] |
| Tool registration, wire fields and errors | MCP adapter registered on the phase 27 factory | Ticket 58 provides `def create_server(store_dir: Path) -> MCPServer:` and initially `return MCPServer("mnv")`. Inspect the integrated factory before adding registration to preserve sibling tool registrations. [VERIFIED: a9d1062:src/mnv/mcp_server.py:5-10] |

<phase_requirements>

## Phase Requirements

| Canonical ID | Planning evidence |
|---|---|
| [MCP-005](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-005-semantic-search-tool) | Shared ranker and CLI parity test below. |
| [MCP-006](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-006-fetch-and-expand) | Stored links, explicit row projections and SDK client tests below. |

</phase_requirements>

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Keep the local embedder pinned and use deterministic offline hash tests. The real model belongs to the opt-in test group. Keep changes small and free of keys or paid services. [VERIFIED: AGENTS.md:7-14]
- Test every change and preserve existing tests. Limit work to this ticket, route extra ideas to a new ticket and write PRs and code comments in English. Apply the PR media rule when changing a user-visible page or its serving module. [VERIFIED: AGENTS.md:14-17]
- Keep requirement prose and changes in OpenSpec under the owner's workflow. GSD reads the linked canonical text, preserves IDs, uses links in planning and lists canonical references. Use GSD for implementation. The milestone archive occurs after merge. [VERIFIED: AGENTS.md:19-24]

## Standard Stack

| Component | Source of version | Use |
|---|---|---|
| DuckDB | `"duckdb==2.0.1"` [VERIFIED: pyproject.toml:5-11] | Existing layer store and read-only connection. |
| NumPy and model2vec | `"numpy>=2.4.6"`, `"model2vec==0.12.1"` [VERIFIED: pyproject.toml:6-11] | Keep the ranker's existing numerical path and recorded embedder selection. |
| Official MCP SDK | Ticket 58 declares `"mcp>=2.3,<3"` and locks `version = "2.3.0"`. [VERIFIED: a9d1062:pyproject.toml:6-12] [VERIFIED: a9d1062:uv.lock:580-582] | Consume the dependency from phase 27. |
| pytest | `name = "pytest"`, `version = "9.2.0"` [VERIFIED: uv.lock:791-795] | Offline client and CLI regression tests. |

## Architecture Patterns

```mermaid
flowchart LR
    C[MCP client] --> F[Phase 27 server factory]
    F --> V[Validate tool arguments]
    V -->|search| R[Shared ranker]
    CLI[CLI] --> R
    R <--> DB[(Local DuckDB store)]
    V -->|fetch| L[Item and requested relation]
    L <--> DB
    R --> P[Project result fields]
    L --> P
    P --> C
    V -->|invalid input| E[SDK tool error]
    L -->|unknown ID| E
    E --> C
```

- Preserve raw labels and text until presentation. The existing segment projection uses `array_to_string(speakers, ', ')`, while the table has `speakers VARCHAR[] NOT NULL`. Carry the original list for MCP and derive the CLI display from it. Meeting rows have `participants VARCHAR[] NOT NULL`, `title VARCHAR NOT NULL` and `summary VARCHAR NOT NULL`. Preserve the current CLI title label independently from participant metadata. [VERIFIED: src/mnv/semantic.py:12-17] [VERIFIED: src/mnv/store.py:33-54] [VERIFIED: src/mnv/cli.py:144-153]
- Bind meeting and item IDs as values in fixed queries. Use the selected table's explicit non-vector fields for fetch, including its relationship fields. Read parent and child rows under the same connection as the requested item. Reconstruct the parent array's order after a batched child lookup. This accommodates meeting names containing punctuation and out-of-order source timestamps. [VERIFIED: src/mnv/store.py:30-65,208-210] [VERIFIED: src/mnv/layers.py:89-92,103-130,159-171]
- Register the two tools on the supplied server instance, capturing its store directory. Map expected input, missing-item and store failures at the boundary. Use the design's SDK v2 return and error conventions and tool descriptions. Keep the first response content item a JSON object. [CITED: openspec/changes/add-mcp-retrieval/design.md, D1–D4] [CITED: openspec/changes/add-mcp-retrieval/specs/mcp/spec.md, MCP-001 and MCP-006]

## Don't Hand-Roll

Reuse the score computation and tie sort, `format_time(hit.start_seconds)`, recorded-store embedder selection and the production MCP factory. Keep the CLI snippet and score display local to the CLI. Avoid parsing CLI output for the implementation or inferring parent IDs by splitting strings. [VERIFIED: src/mnv/semantic.py:31-51] [VERIFIED: src/mnv/cli.py:144-153] [VERIFIED: src/mnv/store.py:45-65] [VERIFIED: a9d1062:src/mnv/mcp_server.py:5-10]

## Common Pitfalls

| Failure | Regression check |
|---|---|
| Global truncation discards the requested meeting | Use a tied query whose global first item belongs to a different meeting from the filter. Assert a specific filtered ID at limit one. The existing tie regression uses `"the"`. [VERIFIED: tests/test_cli_semantic.py:86-97] |
| Segment membership is returned in ingestion or lexical ID order | Add an unsorted input transcript and compare the returned children against the stored ID list, including ties in start time. [VERIFIED: src/mnv/layers.py:89-98,103-130] |
| A formatter rounds or clips before the ranker or fetch uses the source data | Assert numeric scores independently of the CLI's `f"{hit.score:.3f}"`, exercise long snippets and verify complete fetch text. [VERIFIED: src/mnv/cli.py:144-154] [VERIFIED: tests/test_cli_semantic.py:100-110] |
| A direct function test bypasses SDK serialization or hides the error text | Exercise the real client via the phase 27 factory. Inspect success/error flags and serialized content from calls. [VERIFIED: a9d1062:tests/test_mcp_server.py:38-49] [CITED: openspec/changes/add-mcp-retrieval/design.md, D1] |

## Code Examples

The existing CLI parity oracle extracts IDs without depending on its display fields. Reuse this expression on output captured from the CLI against the same test store. [VERIFIED: tests/test_cli_semantic.py:95-97]

```python
[line.split("\t")[2] for line in capsys.readouterr().out.splitlines()]
```

The phase 27 reference uses this in-process client lifetime. Use tool calls inside the same context in the new tests. [VERIFIED: a9d1062:tests/test_mcp_server.py:38-40]

```python
async with mcp.Client(server) as client:
    return await client.list_tools()
```

## Environment Availability

The local version probe reported `uv 0.13.8`. On the inspected ticket 61 tree (`0ee60a6`), the project manifest contains DuckDB, model2vec and NumPy. The phase 27 reference (`a9d1062`) supplies the SDK requirement, lock and factory. Use the integrated phase 27 base for protocol execution. Pure store and ranking work is independently testable. [VERIFIED: uv --version and git ls-tree on the two snapshots] [VERIFIED: pyproject.toml:5-12] [VERIFIED: a9d1062:pyproject.toml:5-13]

## Validation Architecture

**Test framework.** pytest uses `testpaths = ["tests"]` and `addopts = "-m 'not model'"`. The fixture sets `"MNV_EMBEDDER", "hash"` and `"HF_HUB_OFFLINE", "1"`. Reuse the sample corpus via the real ingest path. [VERIFIED: pyproject.toml:31-34] [VERIFIED: tests/conftest.py:4-8] [VERIFIED: tests/test_cli_semantic.py:18-23]

| Coverage | Method | Proposed focused command |
|---|---|---|
| MCP-005 | Client-to-CLI ID parity, all individual layer shapes, filtered top-one, full-precision tie handling, default arguments, invalid calls and bounded text. Reuse the CLI tests for their original assertions. [VERIFIED: tests/test_cli_semantic.py:38-110,131-149] | `uv run pytest -q tests/test_cli_semantic.py tests/test_mcp_retrieval.py -k 'semantic or search'` |
| MCP-006 | Client calls on the sample corpus, both expansion directions, leaf/root absence, plain item shape, full text, nested vector omission, membership order, and missing/invalid input. Compare child identities with the source relationship. [CITED: openspec/changes/add-mcp-retrieval/specs/mcp/spec.md, MCP-006] [VERIFIED: src/mnv/store.py:30-65] | `uv run pytest -q tests/test_mcp_retrieval.py -k fetch` |
| Factory integration | Verify registered tool metadata and one successful search-to-fetch round trip on the production factory. Use the referenced client helper pattern. [VERIFIED: a9d1062:tests/test_mcp_server.py:38-60] | `uv run pytest -q tests/test_mcp_retrieval.py` |

**Wave 0 gap.** Create the proposed `tests/test_mcp_retrieval.py` with a hash-ingested temporary store as part of the first implementation slice. Run focused tests after each task. Run `uv run pytest` and `uv run ruff check .` after the integration wave. This planning pass inspected sources and did not run implementation tests. [VERIFIED: AGENTS.md:7-14]

## Security Domain

Bind each ID and meeting filter as a query parameter. Select operation variants in code and open a fresh read-only connection per call. Return transcript strings as data and mark them as untrusted in tool descriptions. Include a legitimate ID containing an apostrophe in the bound-lookup tests. These checks cover ASVS 5 input validation and injection prevention for this local adapter. [VERIFIED: src/mnv/store.py:208-210] [CITED: openspec/changes/add-mcp-retrieval/design.md, A and D2] [DuckDB Python DB API](https://duckdb.org/docs/2.0/clients/python/dbapi) · [OWASP ASVS V1](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x10-V1-Encoding-and-Sanitization.md) · [OWASP ASVS V2](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x11-V2-Validation-and-Business-Logic.md)

## Open Questions (RESOLVED)

Phase 27's `test_stdio_search` decodes the SDK response as a JSON object and reads its `results` array at revision `b3e1fd1` (tests/test_mcp_server.py, lines 146–154). Plan 30-03 uses that envelope and registers the handlers on the production `create_server(store_dir)` factory from the same revision. Wave 2 requires the phase 27 factory and SDK dependency in the executing checkout. Wave 1 can run on the current ticket branch.

**Confidence.** High for ranking, store relationships and the inspected server signature, based on the implementation and tests cited above. Medium for the final integration surface until phase 27 is present on ticket 61. Researched 2026-12-09.
