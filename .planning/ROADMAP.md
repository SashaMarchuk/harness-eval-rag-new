# Roadmap: Meeting Notes Vectorization

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)
- ✅ **v4.0 Layered embeddings** — Phases 21–25 (shipped 2026-12-09) — [archive](milestones/v4.0-ROADMAP.md)
- ✅ **v5.0 MCP retrieval** — Phases 27–31 (shipped 2026-12-10) — [archive](milestones/v5.0-ROADMAP.md)
- ✅ **v6.0 Providers and readers** — Phases 32–37 (shipped 2026-12-14) — [archive](milestones/v6.0-ROADMAP.md)
- ✅ **v7.0 Collections, turn windows and hybrid search** — Phases 38–41 (shipped 2026-12-15) — [archive](milestones/v7.0-ROADMAP.md)
- ✅ **v8.0 Enrichment, shared access and MCP** — Phases 42–53 (shipped 2026-12-25) — [archive](milestones/v8.0-ROADMAP.md)
- ✅ **v9.0 Answers with citations and per-stage evals** — Phases 54–57 (shipped 2026-12-26) — [archive](milestones/v9.0-ROADMAP.md)
- ✅ **v10.0 Audit every component against open alternatives** — Phases 58–69 (completed 2026-12-27) — [archive](milestones/v10.0-ROADMAP.md)
- ✅ **v11.0 First useful answer within minutes** — Phases 70–78 (completed 2026-12-28) — [archive](milestones/v11.0-ROADMAP.md)

- ✅ **v12.0 Translate to English** — Phases 80–91 (completed 2026-12-29) — [archive](milestones/v12.0-ROADMAP.md)

- ✅ **v14.0 Ranking that works in every language** — Phases 92–97 (completed 2026-12-29) — [archive](milestones/v14.0-ROADMAP.md)

## Setup history

- Phase 79: Ticket 204 - Open milestone v12.0 for parallel lanes — [summary](phases/79-ticket-204-open-milestone-v12-0-for-parallel-lanes/79-01-SUMMARY.md)

- Phase 98: Ticket 229 - Open milestone v15.0 for parallel lanes — [summary](phases/98-ticket-229-open-milestone-v15-0-for-parallel-lanes/98-01-SUMMARY.md)

## v15.0 One store, one way in (milestone 15)

### Phase 99: Page, API and old commands on the one store

**Requirements**: API-001, IDX-001, SRCH-001
**Depends on:** None
**Plans:** 4 plans

- [x] 99-01-PLAN.md — Legacy commands and offline diagnostics
- [x] 99-02-PLAN.md — API and web routes
- [x] 99-03-PLAN.md — File backend cleanup and offline demo
- [x] 99-04-PLAN.md — README and integration checks

### Phase 100: Ingest folders into the default store

**Requirements**: STO-001, STO-003
**Depends on:** Phase 99
**Plans:** 1 plan

- [x] 100-01-PLAN.md — Folder ingestion and default store

### Phase 101: Remove a meeting

**Requirements**: STO-004
**Depends on:** None
**Plans:** 4 plans

- [x] 101-01-PLAN.md — Wave 1, single-store removal and return checks
- [x] 101-02-PLAN.md — Wave 2, query and regression fixtures
- [x] 101-03-PLAN.md — Wave 3, scoped cleanup and readback
- [x] 101-04-PLAN.md — Wave 4, generated histories and final checks

### Phase 102: Rebuild in place

**Requirements**: STO-002, STO-005
**Depends on:** Phase 101
**Plans:** 1 plan

- [x] 102-01-PLAN.md — Rebuild command, checks and error advice

### Phase 103: Clean install on three systems

**Requirements**: CI-002
**Depends on:** Phase 100 and Phase 102
**Plans:** 1 plan

- [x] 103-01-PLAN.md — Clean install script, workflow and Windows faults

### Phase 104: Cite the matching passage

**Requirements**: SEM-006
**Depends on:** Phase 99
**Plans:** 3 plans

- [x] 104-01-PLAN.md — Cite the matching passage
- [x] 104-02-PLAN.md — Connect the API, page and meeting search tool
- [x] 104-03-PLAN.md — Measure and document citations

### Phase 105: Ticket 235 - Close milestone v15.0 and archive one-store

**Requirements**: API-001, IDX-001, SRCH-001, STO-001, STO-002, STO-003, STO-004, STO-005, CI-002, SEM-006
**Depends on:** Phases 99 to 104
**Plans:** 1 plan

- [ ] 105-01-PLAN.md — Audit, archive and close v15.0
