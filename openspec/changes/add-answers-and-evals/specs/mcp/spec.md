## MODIFIED Requirements

### Requirement: MCP-010 Shared HTTP server
`mnv server [--host 127.0.0.1] [--port 8765]` SHALL serve MCP over Streamable HTTP at `/mcp` and `POST /api/ask` (ANS-001), offering `describe`, `search` and `get` only. Each request SHALL carry `Authorization: Bearer <key>`; a key in the URL SHALL be refused. A bad key SHALL get HTTP 401 with `WWW-Authenticate: Bearer`. Requests whose `Host` is not in `server.allowed_hosts`, or that carry an `Origin` not in `server.allowed_origins`, SHALL be refused with HTTP 403.

#### Scenario: No key
- **GIVEN** a server app tested in-process
- **WHEN** a client calls `/mcp` without a key, with an unknown key, with an expired key and with a revoked key
- **THEN** each status is 401 and each response has `WWW-Authenticate: Bearer`

#### Scenario: The right user
- **GIVEN** keys of two users with different grants
- **WHEN** each calls `describe`
- **THEN** each sees only the collections they can read

#### Scenario: Host and origin defaults
- **GIVEN** the default `allowed_hosts: ["127.0.0.1:*", "localhost:*"]` and `allowed_origins: []`
- **WHEN** a request with a valid key arrives with `Origin: https://evil.example`, and another with no `Origin`
- **THEN** the first gets HTTP 403 and the second is served

#### Scenario: No SQL over HTTP
- **WHEN** an HTTP client lists the tools
- **THEN** `run_query` is absent
