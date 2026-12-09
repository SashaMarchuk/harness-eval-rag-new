# Tasks

Built through GSD; see `.planning/`. Needs `add-collections-and-hybrid-search` (milestone 7) merged and archived first. One ticket per group below, in this order.

## 1. Enrichment
- [ ] ENR-001 to ENR-005, `mnv enrich`
- [ ] Recorded replies under `tests/fixtures/enrich/`, synthetic meetings only

## 2. MCP tools on stdio
- [ ] MCP-001 (modified), MCP-007, MCP-008, MCP-009, MCP-011; MCP-002, MCP-005, MCP-006 removed
- [ ] Scenarios that need the HTTP server (MCP-007 "Collections of the caller", MCP-009 "Not found and forbidden look alike") are built in group 4

## 3. Catalog and admin commands
- [ ] ACC-001, ACC-002, ACC-004, ACC-005, ACC-006 and the admin commands
- [ ] Scenarios that need the HTTP server (ACC-002 "Revoked while the server runs", ACC-004 "Expired and revoked", ACC-005 "A denied request", ACC-006 "Response cap" and "The first admin") are built in group 4

## 4. Shared HTTP server
- [ ] MCP-010, `mnv server`; API-001 (modified); ACC-003 and its permission-matrix fixture
- [ ] The server scenarios left over from groups 2 and 3
- [ ] README: the access model with a private, a team and a public collection; connecting a client to `/mcp` with a key; the API-key profile; TLS at a reverse proxy; a systemd unit and a timer example for `sync`, `build` and `enrich`; prompt injection; this milestone's keys in the configuration table (CFG-001)
