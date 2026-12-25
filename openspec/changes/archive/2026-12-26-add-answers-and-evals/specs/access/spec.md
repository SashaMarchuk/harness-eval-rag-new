## MODIFIED Requirements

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
