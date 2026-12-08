# Roadmap: Mini MN Vectorization

## Overview

Milestone v4.0 follows the [add-layered-embeddings proposal](../openspec/changes/add-layered-embeddings/proposal.md).

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)

- 🚧 **v4.0 Layered embeddings** — Phase 21 (active)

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

- [ ] Phase 21: Layered embeddings (ticket #42)

## Phase Details

### Phase 21: Layered embeddings

**Goal:** Deliver the [OpenSpec change](../openspec/changes/add-layered-embeddings/proposal.md).
**Depends on:** Phase 20
**Requirements**: EMB-001, EMB-002, LAY-001, LAY-002, LAY-003, SEM-001, STO-001, STO-002
**Success Criteria** (what must be TRUE):
  1. Verify the scenarios for EMB-001 and EMB-002 in the [embeddings spec](../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md).
  2. Verify the scenarios for LAY-001, LAY-002, and LAY-003 in the [layers spec](../openspec/changes/add-layered-embeddings/specs/layers/spec.md).
  3. Verify the scenarios for STO-001 and STO-002 in the [store spec](../openspec/changes/add-layered-embeddings/specs/store/spec.md).
  4. Verify the scenarios for SEM-001 in the [semantic search spec](../openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md).

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>
