# Phase 74 MCP client config

## User Constraints

Use the existing default and local replay. See group 5, design D3 and D4.

## Project Constraints (from AGENTS.md)

Keep requirements in OpenSpec. Use GSD, synthetic data, offline tests and English comments. Preserve existing tests and avoid local paths in tracked files.

## Phase Requirements

MCP-012 — see the client references and validation map below. Consult MCP-001, MCP-007 through MCP-009 and ONB-003 for integration.

## Summary

Keep rendering in a CLI module. Pass a structured argument list to the existing stdio entry point. [VERIFIED: src/mnv/cli.py:437-442] `return _run_mcp(args, config)`

## Architectural Responsibility Map

The CLI owns rendering. Client configuration owns launch. The existing server owns discovery. [VERIFIED: tests/test_mcp_server.py:61-63] `async with mcp.Client(server) as client:` then `return await client.list_tools()`.

## Standard Stack

Use standard-library JSON and tomllib for decoding. Reuse the installed SDK. [VERIFIED: pyproject.toml:6-13] `requires-python = ">=3.11"`, `"mcp>=2.3,<3"`.

## Architecture Patterns

Use an entry named mnv with command and args. Link each official example in the README.

- Claude Desktop uses mcpServers in claude_desktop_config.json. [CITED: https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server]
- Claude Code uses mcpServers in project .mcp.json. [CITED: https://code.claude.com/docs/en/mcp]
- Cursor uses mcpServers in .cursor/mcp.json. [CITED: https://cursor.com/guides/coding-agent-mcp]
- Codex uses a TOML table under mcp_servers in config.toml. [CITED: https://developers.openai.com/codex/mcp]
- VS Code editor-managed .vscode/mcp.json uses servers. Set type to stdio. The separate Copilot configuration uses mcpServers. [CITED: https://code.visualstudio.com/docs/agents/reference/mcp-configuration]

## Common Pitfalls

Preserve root option placement when launching. Accept the nested option without overriding a root value when omitted. [VERIFIED: src/mnv/cli.py:193-193] `parser.add_argument("--config", type=Path, metavar="FILE", help="configuration file")`. Follow the existing selection order. [VERIFIED: src/mnv/config.py:1163-1167] `selected = path if path is not None else environ.get("MNV_CONFIG")` and `_read_config(Path("mnv.yaml"), missing_ok=True)`. A missing implicit file differs from an explicit missing file. Use a real temporary config for startup tests.

## Don't Hand-Roll

Use the SDK for transport and JSON escaping for string values. Check TOML round trips with Unicode, quotes and backslashes. Keep the installed launcher path intact. [VERIFIED: tests/test_mcp_server.py:19-20] `MNV = Path(sys.executable).with_name("mnv")`.

## Validation Architecture

For MCP-012, parameterize the five clients and both path modes. Parse output independently and use the decoded command and args with a different working directory. Exercise initialization and discovery using the client context. [VERIFIED: tests/test_mcp_server.py:20-21] `OFFLINE_ENV = {"MNV_EMBEDDER": "hash", "HF_HUB_OFFLINE": "1"}`. Check ONB-003 through the CLI with and without debug. Run focused pytest before the full offline suite.

## Security Domain

Input validation applies to client names and serialization. Use a fixed allowlist, structured arguments and sanitized diagnostics. Keep environment secrets out of generated output. Authentication, session management, access control and cryptography remain with the existing server.

## Sources

Official client references appear above. Local evidence comes from the CLI, config loader, project metadata and stdio tests.
