## ADDED Requirements

### Requirement: MCP-012 Client configuration
`mnv mcp config --client NAME [--config FILE]` SHALL print a configuration snippet that starts the local MCP server (MCP-001) for the client `claude-desktop`, `claude-code`, `cursor`, `codex` or `vscode`, in that client's documented format, with absolute paths to the `mnv` executable and the configuration file. An unknown client SHALL be an ONB-003 error that lists the known names.

#### Scenario: Snippet parses and starts the server
- **GIVEN** each known client
- **WHEN** its snippet is printed
- **THEN** it parses as that client's format (JSON or TOML), and the command and arguments in it, run by the test, complete an MCP `initialize` and list the tools of MCP-007 to MCP-009
