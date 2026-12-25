# access Specification

## Purpose
Control who can read each meeting collection and record access decisions.

## Requirements

### Requirement: ACC-001 Catalog and grants
The catalog, the SQLite file `<data_dir>/catalog.sqlite` in WAL mode, SHALL hold users (name, `is_admin`, disabled), optional teams with members, and read grants. A grant SHALL name a collection and a principal: a user, a team or `anyone`. A collection SHALL have no visibility field: without grants only admins can read it; a grant to one user makes it private to that user, a grant to a team shares it with the team, and a grant to `anyone` makes it public to every user with a key.

#### Scenario: A public collection
- **GIVEN** a grant to `anyone` on `handbook`
- **WHEN** any user's readable set is computed
- **THEN** it holds `handbook`

#### Scenario: No grants
- **GIVEN** a collection `board` with no grants
- **WHEN** a non-admin user's readable set is computed
- **THEN** it does not hold `board`

### Requirement: ACC-002 Effective access
A user's readable set SHALL be the union of the collections granted to the user, to the user's teams and to `anyone`; an admin SHALL read every collection; a disabled user SHALL read none. Commands run on the host (sync, add, route, review, build, enrich, users, teams, grants, keys) SHALL be admin actions of whoever runs them; the HTTP server SHALL have no path that changes data. Catalog changes SHALL apply to the next request.

#### Scenario: Through a team
- **GIVEN** Dana in team `ops`, and a grant to `ops` on `incidents`
- **WHEN** Dana's readable set is computed
- **THEN** it holds `incidents`

#### Scenario: Revoked while the server runs
- **GIVEN** a running server process, and a user with a grant on `eng` and an open MCP session
- **WHEN** an admin removes the grant with `mnv grants remove` in another process and the user calls `search` again
- **THEN** the command exits 0 and no `eng` result is returned

### Requirement: ACC-003 One readable set per request
Every HTTP path that returns collection data (`describe`, `search`, `get` and `POST /api/ask`) SHALL compute the caller's readable set once per request and SHALL open no store outside it. An item in an unreadable collection and an item that does not exist SHALL give the same error, and counts SHALL cover readable collections only.

#### Scenario: Permission matrix
- **GIVEN** a fixture with three users (one admin), one team, four collections and grants to a user, a team and `anyone`
- **WHEN** every path above is called as each user, including `get` with an id from an unreadable collection
- **THEN** no text, id, title, count or duplicate link from an unreadable collection appears in any response or error

#### Scenario: Answers respect access
- **GIVEN** the permission-matrix fixture and a fake `answer` command that records the hits it receives
- **WHEN** `POST /api/ask` is called as each user
- **THEN** no hit from a collection the user cannot read reaches the `answer` role or the response

### Requirement: ACC-004 API keys
`mnv keys create --user NAME [--expires DATE]` SHALL print a new key once: the prefix `mnv_` and at least 128 random bits. The catalog SHALL store only its SHA-256, a display hint (prefix and last 4 characters), user, creation time, expiry, last use and revocation. A key SHALL act as its user with that user's current access. `mnv keys revoke` SHALL take effect on the next request.

#### Scenario: Stored hashed
- **WHEN** a key is created
- **THEN** the key text appears in no catalog column, and `mnv keys list` shows only the hint

#### Scenario: Expired and revoked
- **GIVEN** one expired key and one revoked key
- **WHEN** each is used
- **THEN** both are refused as MCP-010 states

### Requirement: ACC-005 Audit log
Each HTTP request SHALL append one JSON line to `<data_dir>/audit.jsonl`: time, request id, key hint, user, tool or endpoint, requested and effective collections, outcome (`ok`, `denied`, `error`), result count and latency. Each change made by `mnv users`, `mnv teams`, `mnv grants` or `mnv keys` SHALL append a line with `actor: cli`, the command and its target. Query and result text SHALL NOT be logged unless `audit.log_queries: true`.

#### Scenario: A denied request
- **GIVEN** a request with a revoked key
- **WHEN** it is refused
- **THEN** one audit line has outcome `denied`, and no query text is in it

#### Scenario: An admin change
- **WHEN** an admin runs `mnv grants add --collection eng --team ops`
- **THEN** one audit line has `actor: cli`, the command and the target `eng`

### Requirement: ACC-006 Limits and admin commands
Each `describe`, `search` and `get` request SHALL be bounded by `limits.max_results` (50 per page), `limits.max_response_chars` (20,000) and `limits.timeout_s` (10); `limits.requests_per_minute` per key SHALL be optional. `mnv users add NAME [--admin]`, `mnv users set NAME --admin|--no-admin|--disable|--enable`, and the add, list and remove commands of `mnv users`, `mnv teams` and `mnv grants` SHALL manage the catalog. Removing or demoting the last admin SHALL be refused.

#### Scenario: Response cap
- **GIVEN** `limits.max_response_chars: 2000`
- **WHEN** a search would return more text
- **THEN** results are cut to fit and the response says it was truncated

#### Scenario: The last admin
- **GIVEN** one admin user
- **WHEN** `mnv users remove` or `mnv users set --no-admin` targets that user
- **THEN** it is refused with exit code 1

#### Scenario: The first admin
- **GIVEN** an empty catalog
- **WHEN** the user runs `mnv users add alex --admin` and `mnv keys create --user alex`
- **THEN** the key reads every collection through the server
