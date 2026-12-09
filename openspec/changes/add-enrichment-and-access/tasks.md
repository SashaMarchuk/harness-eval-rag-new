# Tasks

Built through GSD; see `.planning/`. Needs `add-collections-and-hybrid-search` (milestone 7) merged and archived first. One ticket per group below, in this order.

## 1. Enrichment
- [ ] ENR-001 to ENR-005, `mnv enrich`
- [ ] Recorded replies under `tests/fixtures/enrich/`, synthetic meetings only

## 2. Access control
- [ ] ACC-001 to ACC-006 and the admin commands
- [ ] The permission-matrix fixture of ACC-003
- [ ] README: the access model with a private, a team and a public collection

## 3. MCP tools on stdio
- [ ] MCP-001 (modified), MCP-007, MCP-008, MCP-009, MCP-011; MCP-002, MCP-005, MCP-006 removed

## 4. Shared HTTP server
- [ ] MCP-010, `mnv server`; API-001 (modified)
- [ ] README: connecting a client to `/mcp` with a key; the API-key profile; TLS at a reverse proxy; a systemd unit and a timer example for `sync`, `build` and `enrich`; prompt injection
