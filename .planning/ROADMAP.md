# Roadmap: Mini MN Vectorization

## Overview

Milestone v5.0 follows the [add-mcp-retrieval proposal](../openspec/changes/add-mcp-retrieval/proposal.md). Phase 26 is the milestone placeholder. Map implementation tickets to phases once they are filed.

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)

- ✅ **v4.0 Layered embeddings** — Phases 21–25 (shipped 2026-12-09) — [archive](milestones/v4.0-ROADMAP.md)

- 🚧 **v5.0 MCP retrieval** — Phases 26–31 (active)

## Phases

<details>
<summary>✅ v1.0 Search core (Phases 1-11) — SHIPPED 2026-12-06</summary>

- [x] Phase 1: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001) (1/1 plans) — completed 2026-12-06
- [x] Phase 2: Read .txt transcripts (ticket 2, ING-001) (1/1 plans) — completed 2026-12-06
- [x] Phase 3: Chunking (ticket #4, ING-003) (1/1 plans) — completed 2026-12-06
- [x] Phase 7: Read .vtt transcripts (ticket 3, ING-002) (1/1 plans) — completed 2026-12-06
- [x] Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) (3/3 plans) — completed 2026-12-06
- [x] Phase 9: Chunking: skip utterances with empty text (ticket 7, ING-003) (1/1 plans) — completed 2026-12-06
- [x] Phase 10: Command-line search with citations (ticket 6, SRCH-001) (1/1 plans) — completed 2026-12-06
- [x] Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001) (1/1 plans) — completed 2026-12-06

</details>

<details>
<summary>✅ v2.0 Web page and API (Phases 12-19) — SHIPPED 2026-12-06</summary>

- [x] Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) (2/2 plans) — completed 2026-12-06
- [x] Phase 13: Search API (ticket 20, API-001) (2/2 plans) — completed 2026-12-06
- [x] Phase 14: Search page (ticket 22, WEB-001) (1/1 plans) — completed 2026-12-06
- [x] Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003) (1/1 plans) — completed 2026-12-06
- [x] Phase 16: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001) (1/1 plans) — completed 2026-12-06
- [x] Phase 17: Meeting page: /meetings/<id> (ticket 23, WEB-002) (1/1 plans) — completed 2026-12-06
- [x] Phase 18: Move page rendering out of api.py into web.py (ticket 28) (1/1 plans) — completed 2026-12-06
- [x] Phase 19: mnv serve: run the web app locally (ticket 29) (1/1 plans) — completed 2026-12-06

</details>

<details>
<summary>✅ v3.0 Search result limit (Phase 20) — SHIPPED 2026-12-06</summary>

- [x] Phase 20: mnv search: --limit N option (ticket 38, SRCH-002) (1/1 plans) — completed 2026-12-06

</details>

### v5.0 MCP retrieval

- [ ] **Phase 26: MCP retrieval**
- [ ] **Phase 27: MCP server (ticket 58, MCP-001)**
- [ ] **Phase 28: Let the agent write its own queries (ticket 59)**
- [ ] **Phase 29: Lock down agent queries (ticket 60, MCP-004)**
- [ ] **Phase 30: Search and open context (ticket 61, MCP-005, MCP-006)**
- [ ] **Phase 31: Retrieval eval (ticket 62, EVAL-001)**

## Phase Details

### Phase 26: MCP retrieval

**Goal:** Deliver the [OpenSpec change](../openspec/changes/add-mcp-retrieval/proposal.md).
**Depends on:** Phase 25
**Requirements**: MCP-001, MCP-002, MCP-003, MCP-004, MCP-005, MCP-006, EVAL-001
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for MCP-001, MCP-002, MCP-003, MCP-004, MCP-005, MCP-006 in the [mcp spec](../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md).
  2. Verify the scenarios for EVAL-001 in the [retrieval-eval spec](../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md).

<canonical_refs>
- openspec/changes/add-mcp-retrieval/proposal.md
- openspec/changes/add-mcp-retrieval/design.md
- openspec/changes/add-mcp-retrieval/tasks.md
- openspec/changes/add-mcp-retrieval/specs/mcp/spec.md
- openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md
</canonical_refs>

### Phase 27: MCP server (ticket 58, MCP-001)

**Goal:** Integrate the server and verify the [MCP-001 scenarios](../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server).
**Requirements**: MCP-001
**Depends on:** Phase 25
**Plans:** 2 plans

Plans:
- [x] [27-01-PLAN.md](phases/27-mcp-server-ticket-58-mcp-001/27-01-PLAN.md) — SDK factory, installed stdio command and store preflight
- [x] [27-02-PLAN.md](phases/27-mcp-server-ticket-58-mcp-001/27-02-PLAN.md) — Production tool adapters, client documentation and MCP-001 integration tests

### Phase 28: Let the agent write its own queries (ticket 59)

**Goal:** Deliver ticket 59 against the six MCP-002 and MCP-003 scenarios in the [MCP delta spec](../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md).
**Requirements**: MCP-002, MCP-003
**Depends on:** Phase 25
**External integration prerequisites:** Ticket #58 supplies the MCP server and ticket #60 supplies the bounded query executor.
**Plans:** 1 plan

Plans:
- [x] 28-01-PLAN.md — Publish the live DuckDB schema and verify agent-written SQL through the guarded MCP server.

### Phase 29: Lock down agent queries (ticket 60, MCP-004)

**Goal:** Deliver [MCP-004](../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-004-query-safety-limits) for the MCP-003 query tool.
**Requirements**: MCP-004
**Depends on:** Phase 24 (shipped layer store)
**Plans:** 2/2 plans executed

Plans:
**Wave 1**
- [x] 29-01-PLAN.md — Build and test the guarded DuckDB query executor on an offline store.

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 29-02-PLAN.md — Use the MCP-001 server factory and SDK from ticket 58 for public verification. Share the guarded query route with ticket 59 (MCP-003) in either integration order.

### Phase 30: Search and open context (ticket 61, MCP-005, MCP-006)

**Goal:** Deliver the [MCP-005 and MCP-006 scenarios](../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-005-semantic-search-tool).
**Requirements**: MCP-005, MCP-006
**Depends on:** Phase 27
**Plans:** 3 plans

Plans:
**Wave 1**
- [x] 30-01-PLAN.md — Reuse CLI ranking for filtered search results.
- [x] 30-02-PLAN.md — Open stored items and follow their ordered links.

**Wave 2**
- [x] 30-03-PLAN.md — Register both tools on the shared factory and verify the SDK scenarios.

### Phase 31: Retrieval eval (ticket 62, EVAL-001)

**Goal:** Deliver [EVAL-001](../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md).
**Requirements**: EVAL-001
**Depends on:** Phase 25
**Plans:** 1/1 plans executed

Plans:
- [x] [31-01-PLAN.md](phases/31-retrieval-eval-ticket-62-eval-001/31-01-PLAN.md) — Implement the retrieval evaluator, check both backends and capture CLI measurements.
