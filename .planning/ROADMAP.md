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

- 🚧 **v14.0 Ranking that works in every language (milestone 14)** — Phases 93–97 (active)

## Setup history

- Phase 79: Ticket 204 - Open milestone v12.0 for parallel lanes — [summary](phases/79-ticket-204-open-milestone-v12-0-for-parallel-lanes/79-01-SUMMARY.md)

### Phase 92: Ticket 197 - Open milestone v14.0 for parallel lanes

**Goal:** Open v14.0 for ranking in every language.
**Requirements**: SEM-003, RNK-001, RNK-002, RNK-003, ANS-003, SRC-011
**Depends on:** Phase 91
**Plans:** 1 plan

Plans:
- [x] 92-01-PLAN.md — Register the four task groups and verify the milestone records.

## v14.0 Ranking that works in every language (milestone 14)

### Phase 93: Score fusion and language guard

**Goal:** Score fusion and language guard.
**Requirements**: SEM-003, RNK-001, RNK-002
**Depends on:** None
**Plans:** 3 plans

- [x] [93-01](phases/93-score-fusion-and-language-guard/93-01-PLAN.md) Search settings and guarded fusion
- [x] [93-02](phases/93-score-fusion-and-language-guard/93-02-PLAN.md) Weight tuning and configuration
- [x] [93-03](phases/93-score-fusion-and-language-guard/93-03-PLAN.md) Ranking gate and baseline checks

### Phase 94: Embedder decision

**Goal:** Embedder decision.
**Requirements**: RNK-003
**Depends on:** Phase 93
**Plans:** 5 plans

- [x] [94-01](phases/94-embedder-decision/94-01-PLAN.md) Decision sources and encoder lifetime
- [x] [94-02](phases/94-embedder-decision/94-02-PLAN.md) Replay and audit
- [x] [94-03](phases/94-embedder-decision/94-03-PLAN.md) Store identity and write paths
- [x] [94-04](phases/94-embedder-decision/94-04-PLAN.md) Queries and mixed stores
- [x] [94-05](phases/94-embedder-decision/94-05-PLAN.md) Documentation and regression checks

### Phase 95: Local reranker

**Goal:** Local reranker.
**Requirements**: ANS-003
**Depends on:** None
**Plans:** 1/1 complete

- [x] 95-01-PLAN.md — Optional local reranker

### Phase 96: Whole-second start times

**Goal:** Complete SRC-011.
**Requirements**: SRC-011
**Depends on:** None
**Plans:** 1/1 complete

- [x] 96-01-PLAN.md — Whole-second start times

### Phase 97: Ticket 202 - Close milestone v14.0 and archive ranking-for-every-language

**Goal:** Audit and close v14.0 and archive ranking-for-every-language.
**Requirements**: SEM-003, RNK-001, RNK-002, RNK-003, ANS-003, SRC-011
**Depends on:** Phase 93, Phase 94, Phase 95, Phase 96
**Plans:** 1 plan

Plans:
- [ ] [97-01](phases/97-ticket-202-close-milestone-v14-0-and-archive-ranking-for-eve/97-01-PLAN.md) Audit, archive and close v14.0
