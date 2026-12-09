# Roadmap: Mini MN Vectorization

## Overview

Milestone v4.0 follows the [add-layered-embeddings proposal](../openspec/changes/add-layered-embeddings/proposal.md).

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)

- 🚧 **v4.0 Layered embeddings** — Phases 21–25 (active)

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

### v4.0 Layered embeddings

- [x] Phase 21: Embeddings: local model + test embedder (ticket #44)
- [x] Phase 22: Utterances and topic segments (ticket #45)
- [x] Phase 23: Meeting layer (ticket #46)
- [x] Phase 24: mnv ingest (ticket #47)
- [x] Phase 25: Search by meaning (ticket #48)

## Phase Details

### Phase 21: Embeddings: local model + test embedder (ticket #44)

**Goal:** Deliver the scope of [ticket #44](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/44).
**Depends on:** Phase 20
**Requirements**: EMB-001, EMB-002
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for EMB-001, EMB-002 in the [embeddings spec](../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md).

**Plans:** 3 plans

- [x] [21-01-PLAN.md](phases/21-embeddings/21-01-PLAN.md) — Hash embeddings, the approved project rule, and offline pytest defaults.
- [x] [21-02-PLAN.md](phases/21-embeddings/21-02-PLAN.md) — Pinned model loading, backend selection, quality test, and ticket documentation.
- [x] [21-03-PLAN.md](phases/21-embeddings/21-03-PLAN.md) — Keep the opt-in ranking test cache-only.

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>

### Phase 22: Utterances and topic segments (ticket #45)

**Goal:** Deliver the scope of [ticket #45](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/45).
**Depends on:** Phase 21
**Requirements**: LAY-001, LAY-002
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for LAY-001, LAY-002 in the [layers spec](../openspec/changes/add-layered-embeddings/specs/layers/spec.md).

**Plans:** 2 plans

- [x] [22-01-PLAN.md](phases/22-utterances-and-topic-segments/22-01-PLAN.md) — Build and test linked utterance and topic-segment records with both embedding backends.
- [x] [22-02-PLAN.md](phases/22-utterances-and-topic-segments/22-02-PLAN.md) — Reject transcripts with no retained utterances and verify short meetings.

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>

### Phase 23: Meeting layer (ticket #46)

**Goal:** Deliver the scope of [ticket #46](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/46).
**Depends on:** Phase 22
**Requirements**: LAY-003
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for LAY-003 in the [layers spec](../openspec/changes/add-layered-embeddings/specs/layers/spec.md).

**Plans:** 2 plans

- [x] [23-01-PLAN.md](phases/23-meeting-layer/23-01-PLAN.md) — Build the meeting record and verify its metadata, summary, child links and embedding.
- [x] [23-02-PLAN.md](phases/23-meeting-layer/23-02-PLAN.md) — Preserve exact score ties in the extractive summary.

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>

### Phase 24: mnv ingest (ticket #47)

**Goal:** Deliver the scope of [ticket #47](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/47).
**Depends on:** Phase 21, Phase 22, Phase 23
**Requirements**: STO-001, STO-002
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for STO-001, STO-002 in the [store spec](../openspec/changes/add-layered-embeddings/specs/store/spec.md).

**Plans:** 2/2 plans executed

- [x] [24-01-PLAN.md](phases/24-mnv-ingest/24-01-PLAN.md) — Import transcripts into DuckDB and verify atomic folder imports and BM25 compatibility.
- [x] [24-02-PLAN.md](phases/24-mnv-ingest/24-02-PLAN.md) — Verify repeat imports, meeting replacement, backend selection and offline failures.

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>

### Phase 25: Search by meaning (ticket #48)

**Goal:** Deliver the scope of [ticket #48](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/48).
**Depends on:** Phase 24
**Requirements**: SEM-001
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for SEM-001 in the [semantic-search spec](../openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md).

**Plans:** 1 plan

- [x] [25-01-PLAN.md](phases/25-search-by-meaning/25-01-PLAN.md) — Query the layered store from the terminal and verify ranking, output and diagnostics.

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>
