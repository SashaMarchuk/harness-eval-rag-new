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
- 🚧 **v9.0 Answers with citations and per-stage evals** — Phases 54–56 — [change](../openspec/changes/add-answers-and-evals/proposal.md)

## v9.0 Answers with citations and per-stage evals

### Phase 54: Ticket 143 - Answer mode and cited responses

**Goal:** Group 1 in openspec/changes/add-answers-and-evals/tasks.md
**Requirements**: ANS-001, ANS-002, ANS-003, ANS-004, ANS-005, MCP-010, ACC-003
**Depends on:** Nothing
**Plans:** 4/4 plans complete

Plans:
- [x] 54-01-PLAN.md — CLI and shared answer path
- [x] 54-02-PLAN.md — Ranking, support and documentation
- [x] 54-03-PLAN.md — HTTP, access and verification
- [x] 54-04-PLAN.md — Ticket 147 HTTP command isolation

### Phase 55: Retrieval evals and comparison

**Goal:** Group 2 in openspec/changes/add-answers-and-evals/tasks.md
**Requirements**: EVAL-002, EVAL-003, EVAL-007
**Depends on:** Phase 54
**Plans:** 3/3 plans complete

Plans:
- [x] 55-01-PLAN.md — Retrieval command and scoring
- [x] 55-02-PLAN.md — Configuration comparison
- [x] 55-03-PLAN.md — Gold fixture, measurement and CI

### Phase 56: Judged evals and replay

**Goal:** Group 3 in openspec/changes/add-answers-and-evals/tasks.md
**Requirements**: EVAL-004, EVAL-005, EVAL-006, EVAL-007
**Depends on:** Phase 55
**Plans:** 5/5 plans complete

Plans:
**Wave 1**
- [x] 56-01-PLAN.md — Replay and shared stage runner

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 56-02-PLAN.md — Answer scoring
- [x] 56-03-PLAN.md — Summary scoring
- [x] 56-04-PLAN.md — Extraction scoring

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 56-05-PLAN.md — CLI integration, CI and configuration table

### Phase 57: Ticket 150 - Close milestone v9.0 and archive add-answers-and-evals

**Goal:** Audit the merged results and close v9.0. Schedule OpenSpec maintenance after merge.
**Requirements**: ANS-001, ANS-002, ANS-003, ANS-004, ANS-005, MCP-010, ACC-003, EVAL-002, EVAL-003, EVAL-004, EVAL-005, EVAL-006, EVAL-007
**Depends on:** Phase 56
**Plans:** 2 plans

Plans:
- [ ] 57-01-PLAN.md — Merge audit, retrieval reconciliation and offline suites
- [ ] 57-02-PLAN.md — GSD archive, final checks and maintenance handoff
