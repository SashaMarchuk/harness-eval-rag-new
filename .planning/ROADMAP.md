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

## v10.0 Audit every component against open alternatives

### Phase 58: Ticket 162 - Benchmark set and baseline

**Goal:** Ticket 162 - Benchmark set and baseline
**Requirements**: BEN-001, BEN-002
**Depends on:** Nothing
**Plans:** 1 plan

Plans:
- [x] 58-01-PLAN.md — Benchmark set and baseline

### Phase 59: Benchmark runner and CI

**Goal:** Benchmark runner and CI
**Requirements**: BEN-003, BEN-006
**Depends on:** Phase 58
**Plans:** 1 plan

Plans:
- [x] 59-01-PLAN.md — Ticket 153 benchmark runner, paired comparison and CI

### Phase 60: Chunking audit

**Goal:** Chunking audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 1/1 plans executed

Plans:
- [x] 60-01-PLAN.md — Ticket 154 chunking audit

### Phase 61: Embedding audit

**Goal:** Embedding audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 1 plan

Plans:
- [x] 61-01-PLAN.md — Compare CPU encoders and verify the embedding recommendation

### Phase 62: Vector store audit

**Goal:** Vector store audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 1 plan

Plans:
- [x] 62-01-PLAN.md — Vector store audit

### Phase 63: Lexical search and fusion audit

**Goal:** Lexical search and fusion audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 3 plans

Plans:
**Wave 1**
- [x] 63-01 — Trace a reference query and freeze the fusion weight on the older corpus.

**Wave 2**
- [x] 63-02 — Run three lexical scorers through the same ranking path.

**Wave 3**
- [x] 63-03 — Measure the five configurations and verify the area recommendation.

### Phase 64: Reranking audit

**Goal:** Reranking audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 2 plans

Plans:
- [x] 64-01-PLAN.md — Baselines and CPU adapters
- [x] 64-02-PLAN.md — Measurements, recommendation and replay

### Phase 65: Eval metrics cross-check

**Goal:** Eval metrics cross-check
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 1 plan

Plans:
- [x] 65-01-PLAN.md — Retrieval metrics cross-check and audit decision

### Phase 66: Readers and packaging audit

**Goal:** Readers and packaging audit
**Requirements**: BEN-004
**Depends on:** Phases 58 and 59
**Plans:** 2/2 plans executed

Plans:
**Wave 1**
- [x] 66-01-PLAN.md

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 66-02-PLAN.md

**Cross-cutting constraints:** <!-- gsd:generated -->
- Each candidate's table links to committed evidence with source, license, version, BEN-003 quality and cost on BEN-001 and reasons for missing values (BEN-004 Area audits).

### Phase 67: Decision report

**Goal:** Decision report
**Requirements**: BEN-005
**Depends on:** Phases 58–66
**Plans:** 1 plan

Plans:
- [x] 67-01-PLAN.md — Decision report

### Phase 68: Ticket 194 - Cross-language retrieval audit correction

**Goal:** Trace cross-language retrieval misses and reconcile the affected audit decisions.
**Requirements**: BEN-001, BEN-003, BEN-004, BEN-005
**Depends on:** Phase 67 for report reconciliation only
**Plans:** 1 plan

Plans:
**Wave 1**
- [x] 68-01 — Trace evidence, reproduce affected results and review the decision report.

### Phase 69: Ticket 163 - Close milestone v10.0 and archive the component audit

**Goal:** [To be planned]
**Requirements**: TBD
**Depends on:** Phase 68
**Plans:** 0 plans

Plans:
- [ ] TBD (run $gsd-plan-phase 69 to break down)
