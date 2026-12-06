# Roadmap: Mini MN Vectorization

## Overview

Milestone v3.0 adds a result limit to `mnv search` from `openspec/changes/add-search-limit`. Phases are added per ticket.

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- 🚧 **v3.0 Search result limit** (in progress)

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

### 🚧 v3.0 Search result limit

- [ ] Phase 20: mnv search: --limit N option (ticket 38, SRCH-002) (0/1 plans)

### Phase 20: mnv search: --limit N option (ticket 38, SRCH-002)

**Goal:** `mnv search "<query>"` accepts an optional `--limit N` (1-20, default 5) as specified in openspec/changes/add-search-limit/specs/search/spec.md
**Requirements**: SRCH-002
**Depends on:** Nothing
**Plans:** 1/1 plans executed

Plans:
- [x] 20-01-PLAN.md — `--limit N` on `mnv search` (tracer: limit-one end to end; then default 5 and the 1-20 range; then rejected values and the phase gate)
