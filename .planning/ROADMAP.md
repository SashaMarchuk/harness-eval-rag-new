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

- 🔲 **v12.0 Translate to English** — Phases 80–90 (active)

## Setup history

- Phase 79: Ticket 204 - Open milestone v12.0 for parallel lanes — [summary](phases/79-ticket-204-open-milestone-v12-0-for-parallel-lanes/79-01-SUMMARY.md)

## v12.0 Translate to English

## Phases

### Phase 80: Translator choice

**Requirements**: TRN-002
**Depends on:** None
**Plans:** 2 plans
**Wave 1**
- [x] 80-01-PLAN.md — Benchmark and input checks

**Wave 2**
- [x] 80-02-PLAN.md — Selection and verification

### Phase 81: Other-language questions

**Requirements**: BEN-007
**Depends on:** None
**Plans:** 1 plan
- [x] 81-01 — [Other-language benchmark](phases/81-other-language-questions/81-01-PLAN.md)

### Phase 82: Translate role, ingest and store mode

**Requirements**: TRN-001, TRN-003, TRN-005, TRN-007
**Depends on:** Phase 80 and Phase 81
**Plans:** 5 plans
- [x] 82-01 — [Plan 1](phases/82-translate-role-ingest-and-store-mode/82-01-PLAN.md)
- [x] 82-02 — [Plan 2](phases/82-translate-role-ingest-and-store-mode/82-02-PLAN.md)
- [x] 82-03 — [Plan 3](phases/82-translate-role-ingest-and-store-mode/82-03-PLAN.md)
- [x] 82-04 — [Ticket 254: Long translations and CPU audit](phases/82-translate-role-ingest-and-store-mode/82-04-PLAN.md)
- [x] 82-05 — [Ticket 252: Meeting language detection and batched ingest](phases/82-translate-role-ingest-and-store-mode/82-05-PLAN.md)

### Phase 83: Question translation and results

**Requirements**: TRN-004, TRN-008
**Depends on:** Phase 82
**Plans:** 0 plans

### Phase 84: Measure both modes, set the default

**Requirements**: TRN-006
**Depends on:** Phase 83
**Plans:** 8/8 plans executed
- [x] 84-01-PLAN.md
- [x] 84-02-PLAN.md
- [x] 84-03-PLAN.md
- [x] 84-04-PLAN.md
- [x] 84-05-PLAN.md
- [x] 84-06-PLAN.md
- [x] 84-07-PLAN.md
- [x] 84-08-PLAN.md

### Phase 85: Ticket 174 - Reader input limits

**Requirements**: SEC-001
**Depends on:** None
**Plans:** 4 plans

- [x] 85-01-PLAN.md — Folder sync and configuration
- [x] 85-02-PLAN.md — Format checks and Drive
- [x] 85-03-PLAN.md — Direct and cached ingestion
- [x] 85-04-PLAN.md — Ticket 249, one-line Whisper JSON

### Phase 87: Ticket 176 - Path checks for every entry point

**Requirements**: SEC-003
**Depends on:** Phase 79
**Plans:** 2 plans

- [x] 87-01-PLAN.md — Ticket 176 path checks and verification
- [x] 87-02-PLAN.md — Ticket 251 Drive sync, linked stores and routing tests

### Phase 88: Ticket 177 - Dependency audit in CI

**Requirements**: SEC-004
**Depends on:** None
**Plans:** 1 plan

- [ ] 88-01-PLAN.md — Dependency audit in CI

### Phase 89: Ticket 178 - Synthetic generator and scale floors

**Requirements**: QLT-001, QLT-002
**Depends on:** None
**Plans:** 1 plan

- [x] 89-01-PLAN.md — Synthetic generator and scale floors

### Phase 90: Ticket 179 - Public QMSum benchmark

**Requirements**: QLT-003
**Depends on:** Phase 89
**Plans:** 1 plan

- [x] 90-01-PLAN.md — Public QMSum benchmark

### Phase 91: Ticket 210 - Close milestone v12.0 and archive both changes

**Goal:** Audit merged evidence and complete GSD before separate OpenSpec maintenance.
**Requirements**: TRN-001, TRN-002, TRN-003, TRN-004, TRN-005, TRN-006, TRN-007, TRN-008, BEN-007, SEC-001, SEC-002, SEC-003, SEC-004, SEC-005, QLT-001, QLT-002, QLT-003
**Depends on:** Phase 79, Phase 80, Phase 81, Phase 82, Phase 83, Phase 84, Phase 85, Phase 87, Phase 88, Phase 89, Phase 90
**Plans:** 1 plan

Plans:
- [ ] 91-01-PLAN.md — Audit merged records, complete GSD and verify separate OpenSpec maintenance
