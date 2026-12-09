## ADDED Requirements

### Requirement: ACC-001 Catalog and grants
The catalog `<data_dir>/catalog.duckdb` SHALL hold users (name, `is_admin`, disabled), optional teams with members, and grants. A grant SHALL name a collection, a principal (`user`, `team` or `anyone`) and a permission (`read` or `write`). A collection SHALL have no visibility field: without grants only admins can use it; a grant to `anyone` makes it public to every user with a key.

#### Scenario: A public collection
- **GIVEN** a grant `read` to `anyone` on `handbook`
- **WHEN** any user's readable set is computed
- **THEN** it holds `handbook`

#### Scenario: No grants
- **GIVEN** a collection `board` with no grants
- **WHEN** a non-admin user's readable set is computed
- **THEN** it does not hold `board`

### Requirement: ACC-002 Effective permissions
A user's permission on a collection SHALL be the union of grants to the user, the user's teams and `anyone`; `write` SHALL imply `read`; admins SHALL have both everywhere; a disabled user SHALL have none. `write` SHALL allow ingest, routing decisions, review, enrichment and deletion in that collection; only admins SHALL manage users, teams, keys and grants. Changes SHALL apply to the next request.

#### Scenario: Through a team
- **GIVEN** Dana in team `ops`, and a `read` grant to `ops` on `incidents`
- **WHEN** Dana's readable set is computed
- **THEN** it holds `incidents`

#### Scenario: Revoked at once
- **GIVEN** a user with a `read` grant on `eng` and an open MCP session
- **WHEN** an admin removes the grant and the user calls `search` again
- **THEN** no `eng` result is returned

### Requirement: ACC-003 One readable set per request
Every path that returns collection data (`describe`, `search`, `get`, `ask`, and eval retrieval over the HTTP server) SHALL compute the caller's readable set once per request and SHALL open no store outside it. An item in an unreadable collection and an item that does not exist SHALL give the same error, and counts SHALL cover readable collections only.

#### Scenario: Permission matrix
- **GIVEN** a fixture with three users, one team, four collections and grants covering read, write, team and anyone
- **WHEN** every path above is called as each user, including `get` with an id from an unreadable collection
- **THEN** no text, id, title, count or duplicate link from an unreadable collection appears in any response, error or audit record

### Requirement: ACC-004 API keys
`mnv keys create --user NAME [--expires DATE]` SHALL print a new key once: the prefix `mnv_` and at least 128 random bits. The catalog SHALL store only its SHA-256, a display hint (prefix and last 4 characters), user, creation time, expiry, last use and revocation. A key SHALL act as its user with that user's current permissions. `mnv keys revoke` SHALL take effect on the next request.

#### Scenario: Stored hashed
- **WHEN** a key is created
- **THEN** the key text appears in no catalog column, and `mnv keys list` shows only the hint

#### Scenario: Expired and revoked
- **GIVEN** one expired key and one revoked key
- **WHEN** each is used
- **THEN** both are refused as ACC-005 and MCP-010 state

### Requirement: ACC-005 Audit log
Each HTTP request SHALL append one JSON line to `<data_dir>/audit.jsonl`: time, request id, key hint, user, tool or endpoint, requested and effective collections, outcome (`ok`, `denied`, `error`), result count and latency. Query text and result text SHALL NOT be logged unless `audit.log_queries: true`.

#### Scenario: A denied request
- **GIVEN** a request with a revoked key
- **WHEN** it is refused
- **THEN** one audit line has outcome `denied`, and no query text is in it

### Requirement: ACC-006 Limits and admin commands
Each request SHALL be bounded by `limits.max_results` (50), `limits.max_response_chars` (20,000) and `limits.timeout_s` (10); `limits.requests_per_minute` per key SHALL be optional. `mnv users`, `mnv teams`, `mnv grants` and `mnv keys` SHALL add, list and remove their records, and SHALL refuse to remove the last admin.

#### Scenario: Response cap
- **GIVEN** `limits.max_response_chars: 2000`
- **WHEN** a search would return more text
- **THEN** results are cut to fit and the response says it was truncated

#### Scenario: The last admin
- **GIVEN** one admin user
- **WHEN** `mnv users remove` or `mnv users set --no-admin` targets that user
- **THEN** it is refused with exit code 1
