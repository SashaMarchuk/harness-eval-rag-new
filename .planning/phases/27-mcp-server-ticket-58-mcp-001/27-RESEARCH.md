# Phase 27 research · MCP server, ticket 58

Research date 2026-12-09. Confidence is high for observed SDK and repository behavior, medium for integration sequencing until the sibling handlers are available.

## User Constraints

Use the active OpenSpec change as the behavior contract. Phase 27 owns the server integration and MCP-001 acceptance tests. The sibling issues assign the tool implementations and SQL safety separately. [VERIFIED: .planning/ROADMAP.md:78-82, “MCP-001”] [CITED: GitHub issues [58](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/58), [59](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/59), [60](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/60), [61](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/61)]

<canonical_refs>

- openspec/changes/add-mcp-retrieval/proposal.md
- openspec/changes/add-mcp-retrieval/design.md
- openspec/changes/add-mcp-retrieval/specs/mcp/spec.md
- openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md (milestone reference only)

</canonical_refs>

## Summary

Use a small CLI branch and a single server factory. Register the four public tools there, with typed SDK-visible parameters and descriptions. Let the real handler functions own execution. Keep only the store directory in closures. Defer final composition and acceptance until the handler and safety commits are available together. A missing handler is an integration dependency. Substituting test responses or exposing unrestricted SQL would give a misleading green result. [CITED: change design D1–D4 and issues 58–61 above]

The installed official SDK passed a local, offline in-process probe using a dictionary return value and read-only annotation. The list response exposed its entries through `.tools` and the call returned a JSON object in the first text item. This verifies the SDK seam independently of application acceptance. [VERIFIED: official mcp 2.3.0 runtime probe, output `read_value True False {'value': 7}`] [CITED: [official release](https://pypi.org/project/mcp/2.3.0/)]

## Architectural Responsibility Map

| Capability | Owner | Boundary |
|---|---|---|
| Command dispatch and missing store | CLI, #58 | Validate the file before starting transport. Reuse the current store option default and one-line stderr convention. [VERIFIED: src/mnv/cli.py:40-43,86-95, `default=DEFAULT_INDEX_DIR`, `return 1`] |
| Factory, descriptors, stdio, JSON acceptance | SDK adapters, #58 | The factory is shared by in-process clients and the command. Keep stdout available for protocol traffic. [CITED: design D1 and [MCP transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)] |
| Schema and SQL output | Query handlers, #59 | Bind ordinary functions from the owning implementation to the adapters. [CITED: issue 59] |
| SQL execution policy | Query safety, #60 | The production SQL call must pass through the complete safety implementation before execution. [CITED: issue 60, design D2–D3] |
| Retrieval and hierarchy | Search and fetch handlers, #61 | Reuse semantic ranking and ingest data. The existing ranking function already selects the store's embedder and sorts hits. [VERIFIED: src/mnv/semantic.py:31-51, `hits.sort(key=lambda hit: (-hit.score, hit.item_id))`] [CITED: issue 61] |

## Project Constraints (from AGENTS.md)

- Run `uv sync`, `uv run pytest`, and `uv run ruff check .`. Keep the default tests offline with the deterministic hash embedder. Preserve the pinned local-model policy and separate opt-in model tests. Use no API keys or paid services. [VERIFIED: AGENTS.md:7-14]
- Test each change and keep every existing test active and at least as strict. Stay within the ticket and file extra ideas separately. Use English for code comments and PRs. Visible page changes require the PR media described in PRC-001. [VERIFIED: AGENTS.md:14-17]
- Keep behavioral text in OpenSpec. Read the full linked spec and list the proposal, design and delta specs as canonical references. GSD implements changes and never edits the specs. At milestone creation, index the original OpenSpec IDs and titles without a requirements interview or invented scope. Archive after milestone PR merge. [VERIFIED: AGENTS.md:19-24]

<phase_requirements>

## Phase Requirements

| ID | Title and source | Planning support |
|---|---|---|
| MCP-001 | [Local MCP server](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server) | Registration, transport, CLI preflight and six public-client tests. [VERIFIED: .planning/REQUIREMENTS.md:3, “Local MCP server”] |

</phase_requirements>

## Standard Stack

| Component | Selection and evidence |
|---|---|
| Official Python MCP SDK | Use the design's `mcp>=2.3,<3`. PyPI lists 2.3.0 released 2026-10-02. Use the base package with the project's existing console script. [VERIFIED: openspec/changes/add-mcp-retrieval/design.md:28-37, `mcp>=2.3,<3`] [CITED: [PyPI release](https://pypi.org/project/mcp/2.3.0/)] |
| Existing store | Retain `duckdb==2.0.1`. Ingest creates the database using `destination = store_dir / STORE_FILE`, with `STORE_FILE = "layers.duckdb"`. [VERIFIED: pyproject.toml:5-12, src/mnv/store.py:22-23,225-238] |
| Test and lint | Existing lock records pytest `version = "9.2.0"` and Ruff `version = "0.17.6"`. Use `asyncio.run` in ordinary pytest functions for client exercises. [VERIFIED: uv.lock:792-794,881-883 and local SDK probe] |

## Package Legitimacy Audit

| Package | Registry / release age | Weekly downloads | Source | Gate result and disposition |
|---|---|---|---|---|
| `mcp` | PyPI, first release 2024-11-20 | 97,564,435 on research date | [Official repository](https://github.com/modelcontextprotocol/python-sdk) | `SUS`, sole reason `unknown-downloads`. [WARNING: flagged as suspicious — verify before using.] Include the GSD package-provenance checkpoint before adding the project dependency. Its independent evidence is already available here. [VERIFIED: GSD PyPI package-legitimacy query and pip index versions] [CITED: [PyPI project metadata](https://pypi.org/pypi/mcp/json), [download statistics](https://pypistats.org/api/packages/mcp/recent)] |

The release's repository field points to the official MCP organization. The independently observed count supplies the missing signal while preserving the raw verdict. The planned dependency change also needs the strict manifest test updated in lockstep. It currently checks `assert data["project"]["dependencies"] == [`; keep the full-list comparison. [VERIFIED: tests/test_console_script.py:18-25] [CITED: [release metadata](https://pypi.org/pypi/mcp/2.3.0/json)]

## Architecture Patterns

```text
CLI -> store file exists? -> missing -> one diagnostic and exit
              | present
              v
         factory -> SDK stdio <-> MCP client
              ^                       |
              |                       v
in-process client ------------> same registered tools
                                      |
                        schema / guarded SQL / search / fetch
                                      |
                         per-call store access -> JSON response
```

**Integration order.** Land the dependency and its manifest assertion before sibling integration if needed. Implement the server's ordinary typed adapters, then bind them to the sibling modules' actual exported functions. A sibling handler must be callable without importing the CLI or factory. Wrap sibling domain errors once at the SDK boundary if the handler does not already raise the agreed SDK error. Verify the real server only on a checkout that contains the sibling implementations. The plan can express independent tests and wiring work before that point without adding a substitute query implementation. [CITED: issues 58–61, design D1–D4]

**Connection ownership.** Give each handler the directory or a call-scoped connection, whichever its production API expects. Avoid a second adapter-owned connection around a handler that already opens its own. Leave no connection alive in the server between calls. Test the same client before and after a real ingest. Existing ingest commits then closes its connection, and semantic search opens its own read-only connection. [VERIFIED: src/mnv/store.py:181-183,220-222, `conn.commit()`; src/mnv/semantic.py:31-37, `with duckdb.connect(str(path), read_only=True) as conn:`] [CITED: design D2]

## Don't Hand-Roll

Use the SDK for JSON-RPC, tool schemas, annotations, error transport and subprocess lifecycle. Return the handler's dictionary directly. Use the canonical SQL executor for arbitrary input and the existing semantic implementation for ranking. A count-only query special case or a fabricated schema could make one acceptance scenario pass while bypassing production integration. [CITED: design D1, D2 and D4] [VERIFIED: official SDK 2.3.0 dictionary-return probe]

## Common Pitfalls

- Accessing a list response as a bare list fails to exercise the real API. Inspect `(await client.list_tools()).tools`, `annotations.read_only_hint`, `result.is_error`, and `result.content[0].text`. [VERIFIED: SDK 2.3.0 runtime probe]
- The stdio client forwards a small default environment. On this host its keys were `HOME, LOGNAME, PATH, SHELL, TERM, USER`. Set `MNV_EMBEDDER` and `HF_HUB_OFFLINE` explicitly on the child for hermetic tests. Locate the installed project executable alongside the test interpreter, matching existing console tests. [VERIFIED: mcp.client.stdio.get_default_environment runtime probe; tests/conftest.py:4-8, `"MNV_EMBEDDER", "hash"`, `"HF_HUB_OFFLINE", "1"`; tests/test_console_script.py:14-15, `MNV = Path(sys.executable).parent / "mnv"`]
- A successful query only after reconnecting misses the live-server scenario. Keep the client open, issue the first count, ingest the third file, and issue the second count. Existing ingest accepts an individual file. [VERIFIED: src/mnv/store.py:161-164, `return [path]`] [CITED: MCP-001 final scenario]

## Code Examples

Test body inside an async function after creating the real server and a valid hash store. [VERIFIED: SDK 2.3.0 probe] [CITED: design D1; MCP-001]

```python
async with mcp.Client(server) as client:
    tools = (await client.list_tools()).tools
    assert all(tool.annotations.read_only_hint is True for tool in tools)
    result = await client.call_tool("semantic_search", {"query": "status page"})
    assert result.is_error is False
    assert isinstance(json.loads(result.content[0].text), dict)
```

## Environment Availability

The research host supplied uv 0.13.8 and Python 3.15.2. An isolated offline uv environment could import SDK 2.3.0, start an in-process client and complete a real SDK call. Project installation, lock regeneration and application acceptance belong to execution. [VERIFIED: uv, python3, pip index and isolated SDK commands on 2026-12-09]

## Validation Architecture

Use existing pytest configuration and the offline autouse fixture. The default marker filter is `addopts = "-m 'not model'"`. Add a dedicated integration module, proposed as `tests/test_mcp_server.py`. The selectors below are proposed test names. [VERIFIED: pyproject.toml:31-34; tests/conftest.py:4-8]

| MCP-001 scenario reference | Test selector | Evidence to capture |
|---|---|---|
| The tool list | `test_tool_list` | Compare sorted names and length to the canonical list and inspect each annotation. |
| Over stdio | `test_stdio_search` | Launch the installed CLI with SDK stdio parameters, call search, and examine the nonempty result list. |
| Tool results are JSON | `test_tool_results_are_json` | Parameterize one successful real call per tool. Assert success, parse the first text item and assert dictionary type. |
| Transcript text is marked untrusted | `test_transcript_descriptions` | Inspect all three descriptions from the client and check both parts of the warning. |
| No store | `test_missing_store` | Run the installed CLI against an empty directory. Inspect exit status, stdout and individual stderr lines. |
| New meetings are seen without a restart | `test_live_ingest` | Use two actual sample files, establish a client, read the initial count, ingest the remaining file, and verify the second result from the same client. |

The authoritative assertions and inputs for all six rows are in [MCP-001](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server). Quick check after a task: `uv run pytest -q tests/test_mcp_server.py tests/test_console_script.py`. Full phase check: `uv run pytest` and `uv run ruff check .`. Plan for the new module and isolated hash-store fixtures in the first test task. Run the complete acceptance matrix after integration. The research probe covers only the SDK.

## Security Domain

For this local stdio change, use the ASVS 5.0 headings V2 (validation), V13 (configuration) and V16 (error handling) as review lenses. Verify public tool metadata at registration, route SQL to its safety owner, and keep diagnostics separate from protocol output. The OpenSpec proposal scopes transport to the local user. Authentication, remote sessions and application-managed cryptography introduce no phase work. The labels communicate trust to clients and the SQL boundary enforces access independently. [CITED: [OWASP ASVS 5.0 chapter index](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en), change proposal §Non-goals, design §A, [MCP tool metadata](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)]

## State of the Art

The official SDK release documents its v2 server and client APIs. The installed v2.3.0 exposes the factory class in `mcp.server.mcpserver` and the synchronous `run` method defaults to stdio. [VERIFIED: local inspection of MCPServer.run and in-process probe] [CITED: [official release documentation](https://pypi.org/project/mcp/2.3.0/)]

## Open Questions

The sibling handler module names, signatures and commit availability are implementation inputs. Inspect their actual exports before wiring. Keep handler internals with their owning tickets and use a combined checkout for final evidence. No product decision is required to plan this phase. [CITED: issues 59–61]

## Assumptions Log

The proposed test paths, selectors and order of work are planning recommendations. No unverified library behavior or sibling module name is assumed.

## Sources and Confidence

- **High for observed behavior.** Local SDK 2.3.0 probe, source and test definitions cited above. The probe ran in isolation using the cached SDK. It did not exercise application handlers. [VERIFIED: runtime probe]
- **Medium for integration sequence.** The ticket boundaries and design support the proposed order. Confirm the callable interfaces against the handler commits during execution. [CITED: issues 58–61, design D1–D4]
