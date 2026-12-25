# Roadmap: Meeting Notes Vectorization

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)
- ✅ **v4.0 Layered embeddings** — Phases 21–25 (shipped 2026-12-09) — [archive](milestones/v4.0-ROADMAP.md)
- ✅ **v5.0 MCP retrieval** — Phases 27–31 (shipped 2026-12-10) — [archive](milestones/v5.0-ROADMAP.md)
- ✅ **v6.0 Providers and readers** — Phases 32–37 (shipped 2026-12-14) — [archive](milestones/v6.0-ROADMAP.md)
- ✅ **v7.0 Collections, turn windows and hybrid search** — Phases 38–41 (shipped 2026-12-15) — [archive](milestones/v7.0-ROADMAP.md)
- 🚧 **v8.0 Enrichment, shared access and MCP** — Phases 42–45 (in progress)

## v8.0 Phases

Phase order and scope follow the [OpenSpec tasks](../openspec/changes/add-enrichment-and-access/tasks.md).

- [x] Phase 42: Enrichment
- [x] Phase 43: MCP tools on stdio
- [x] Phase 44: Catalog and admin commands
- [ ] Phase 45: Shared HTTP server

## Phase Details

### Phase 42: Enrichment

**Goal:** Deliver [OpenSpec task group 1](../openspec/changes/add-enrichment-and-access/tasks.md).
**Depends on:** None
**Requirements**: ENR-001, ENR-002, ENR-003, ENR-004, ENR-005
**Success Criteria**:
  1. Verify the ENR-001 through ENR-005 scenarios assigned to #114. The remaining ENR-002 language check is tracked in #121.
  2. Run the recorded-reply fixture checks defined in task group 1.
**Plans:** 5/5 plans executed
**Wave 1**
- [x] 42-01-PLAN.md — Publish meeting and segment notes

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 42-02-PLAN.md — Validate and persist extracted items

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 42-03-PLAN.md — Cache validated work and preview costs

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 42-04-PLAN.md — Enforce run budgets and verify resume

**Wave 5**
- [x] 42-06-PLAN.md — Link enrichment decisions to canonical provisions (ticket 130)

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md
</canonical_refs>

**Segment language follow-up**
- [x] [42-05-PLAN.md](phases/42-enrichment/42-05-PLAN.md) — [Verified ticket 121](phases/42-enrichment/42-121-VERIFICATION.md) with the recorded meeting.

### Phase 43: MCP tools on stdio

**Goal:** Deliver [OpenSpec task group 2](../openspec/changes/add-enrichment-and-access/tasks.md).
**Depends on:** Phase 42
**Requirements**: MCP-001, MCP-002, MCP-005, MCP-006, MCP-007, MCP-008, MCP-009, MCP-011
**Success Criteria**:
  1. Verify the stdio scenarios of MCP-001, MCP-007, MCP-008, MCP-009 and MCP-011.
  2. Verify the removals and migrations in MCP-002, MCP-005 and MCP-006.
**Plans:** 4/4 plans executed

- [x] 43-01-PLAN.md — Stdio modes, collection discovery and local SQL eligibility
- [x] 43-02-PLAN.md — Hybrid search, paging and enriched hits
- [x] 43-03-PLAN.md — Item lookup, citations and expansion
- [x] 43-04-PLAN.md — Client migration, subprocess tests and stdio documentation

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/mcp/spec.md
</canonical_refs>

### Phase 44: Catalog and admin commands

**Goal:** Deliver [OpenSpec task group 3](../openspec/changes/add-enrichment-and-access/tasks.md).
**Depends on:** None
**Requirements**: ACC-001, ACC-002, ACC-004, ACC-005, ACC-006
**Success Criteria**:
  1. Verify the catalog and CLI scenarios of ACC-001, ACC-002, ACC-004, ACC-005 and ACC-006.
  2. Verify the admin command checks in task group 3.
**Plans:** 2
**Wave 1**
- [x] 44-01-PLAN.md — Catalog principals, grants and effective access

**Wave 2**
- [x] 44-02-PLAN.md — API keys and group 3 regression checks

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/access/spec.md
</canonical_refs>

### Phase 45: Shared HTTP server

**Goal:** Deliver [OpenSpec task group 4](../openspec/changes/add-enrichment-and-access/tasks.md).
**Depends on:** Phases 43 and 44
**Requirements**: MCP-010, API-001, ACC-003
**Success Criteria**:
  1. Verify all MCP-010, API-001 and ACC-003 scenarios.
  2. Verify the HTTP scenarios of MCP-007, MCP-009, MCP-011, ACC-002, ACC-004, ACC-005 and ACC-006 left to task group 4.
  3. Verify the README items in task group 4, including its CFG-001 reference.
**Plans:** 5
**Wave 1**
- [x] 45-01-PLAN.md — Authenticate an MCP session and call describe
- [x] 45-02-PLAN.md — Local listener and configuration

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 45-03-PLAN.md — Shared listener and collection isolation

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 45-04-PLAN.md — Request limits and audit records

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 45-05-PLAN.md — Operator guide and offline verification

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/changes/add-enrichment-and-access/specs/mcp/spec.md
- openspec/changes/add-enrichment-and-access/specs/api/spec.md
- openspec/changes/add-enrichment-and-access/specs/access/spec.md
</canonical_refs>

## Progress

| Phase | Plans Complete | Status | Completed |
|---|---|---|---|
| 42. Enrichment | 5/5 | Complete | 2026-12-25 |
| 43. MCP tools on stdio | 4/4 | Complete | 2026-12-25 |
| 44. Catalog and admin commands | 2/2 | Complete | 2026-12-20 |
| 45. Shared HTTP server | 5/5 | Executed, review pending | — |
| 50. Ticket 127 - Enrichment cache replay after partial rejection | 1/1 | Complete | 2026-12-25 |
| 52. Ticket 137 - Short segment phrase validation and replay | 1/1 | Complete | 2026-12-25 |
| 53. Ticket 141 - Close milestone v8.0 | 0/2 | Not started | - |

## Standalone bug fixes

### Phase 46: Ticket 82 - Uvicorn access-log credential redaction

**Requirements**: [CFG-003](../openspec/specs/providers/spec.md)
**Depends on:** Nothing
**Plans:** 1/1 plans executed

- [x] 46-01-PLAN.md — Redact configured values in Uvicorn access output and verify ordinary access logging.

### Phase 47: Ticket 120 - Command-provider cleanup on proc_environ failure

**Requirements**: [CFG-007](../openspec/specs/providers/spec.md)
**Depends on:** Nothing
**Plans:** 1/1 plans executed

- [x] 47-01-PLAN.md — Reproduce the environment-read failure, repair cleanup and verify provider behavior.

### Phase 48: Ticket 123 - MCP query embedding prefix checks

**Requirements**: [STO-002](../openspec/specs/store/spec.md)
**Depends on:** Nothing
**Plans:** 1/1 plans executed

**Wave 1**
- [x] 48-01-PLAN.md — Verify both MCP query paths against stored prefix metadata.

### Phase 49: Ticket 88 - Command-provider timeout containment

**Requirements**: [CFG-007](../openspec/specs/providers/spec.md)
**Depends on:** Nothing
**Plans:** 1/1 plans executed

**Wave 1**
- [x] 49-01-PLAN.md — Document timeout cleanup and verify slot reuse with a rebuilt worker environment.

### Phase 50: Ticket 127 - Enrichment cache replay after partial rejection

**Goal:** Resolve the partial-rejection replay case in ticket 127.
**Requirements**: [ENR-005](../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md)
**Depends on:** Phase 42
**Plans:** 1/1 plans executed

Plans:
- [x] [50-01-PLAN.md](phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-01-PLAN.md) — Repair the segment cache write and verify replay through the offline CLI.

### Phase 51: Ticket 105 - Duplicate links after Google Doc title changes to .txt

**Requirements**: [SRC-008](../openspec/specs/sources/spec.md), [COL-004, COL-005, COL-006](../openspec/specs/collections/spec.md), [STO-001](../openspec/specs/store/spec.md)
**Depends on:** Nothing
**Plans:** 1/1 plans executed

**Wave 1**
- [x] 51-01-PLAN.md — Track Drive export status and test retained duplicate links after renames.

### Phase 52: Ticket 137 - Short segment phrase validation and replay

**Goal:** Resolve ticket 137.
**Requirements**: [ENR-002](../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md)
**Depends on:** Phase 42, Phase 50
**Plans:** 1/1 plans executed

Plans:
- [x] [52-01-PLAN.md](phases/52-ticket-137-short-segment-phrase-validation-and-replay/52-01-PLAN.md) — Ticket 137 CLI regressions and shared language validation.

### Phase 53: Ticket 141 - Close milestone v8.0

**Goal:** Close milestone v8.0 and archive `add-enrichment-and-access`.
**Requirements**: none (milestone closeout)
**Depends on:** Phase 42, Phase 43, Phase 44, Phase 45, Phase 46, Phase 47, Phase 48, Phase 49, Phase 50, Phase 51, Phase 52
**Plans:** 2 plans

Plans:
- [ ] [53-01-PLAN.md](phases/53-ticket-141-close-milestone-v8-0/53-01-PLAN.md) — Audit and archive.
- [ ] [53-02-PLAN.md](phases/53-ticket-141-close-milestone-v8-0/53-02-PLAN.md) — Complete and verify.
