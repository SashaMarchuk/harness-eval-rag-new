# Roadmap: Mini MN Vectorization

## Overview

Milestone v2.0 builds the web page and API from `openspec/changes/add-web-ui`. Phases are added per ticket.

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- 🚧 **v2.0 Web page and API** (in progress)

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

### 🚧 v2.0 Web page and API

### Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002)

**Goal:** A client can open one meeting from the saved index through the meeting endpoint, as API-002 specifies (openspec/changes/add-web-ui/specs/api/spec.md). The saved index carries each meeting's title and utterances (CONTEXT D-07).
**Requirements**: API-002
**Depends on:** Phase 11
**Plans:** 2/2 plans executed

Plans:
**Wave 1**
- [x] 12-01-PLAN.md — Approve and install fastapi and httpx2 (blocking-human legitimacy checkpoint), pin the new dependency list

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 12-02-PLAN.md — Tracer: known meeting from saved index to GET /api/meetings/{id}; then 404, empty list, title fallback, order, and fixed 503

### Phase 13: Search API (ticket 20, API-001)

**Goal:** Clients can search the saved index over HTTP and get cited results as JSON. Requirement: API-001 (text in openspec/changes/add-web-ui/specs/api/spec.md).
**Requirements**: API-001
**Depends on:** Phase 11
**Plans:** 2/2 plans executed

Plans:
- [x] 13-01-PLAN.md — Tracer: GET /api/search end to end (fastapi added), titles stored in the index (format 2), six fields, old index gives 503
- [x] 13-02-PLAN.md — 503 for a missing or damaged index, 400 for bad q, k limits results (1 to 20) with search(limit)

### Phase 14: Search page (ticket 22, WEB-001)

**Goal:** A person can search the transcripts from an HTML page at `/` in the existing FastAPI app and see cited results or a clear message when nothing matches. Requirement: WEB-001 (text in openspec/changes/add-web-ui/specs/web/spec.md).
**Requirements**: WEB-001
**Depends on:** Phase 11
**Plans:** 1/1 plans executed

Plans:
- [x] 14-01-PLAN.md — Tracer: form at / submits `status page` and lists the incident retro (shared search helper with /api/search); then fields, `No matches found.`, five results, escaping, no links; blank query plain page and 503 page for a missing or damaged index

### Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003)

**Goal:** A person who clicks a search result lands on the cited line of that meeting, highlighted and in view. Requirement: WEB-003 (text in openspec/changes/add-web-ui/specs/web/spec.md).
**Requirements**: WEB-003
**Depends on:** Phase 11 (the search page, WEB-001, and the meeting view, WEB-002, must exist first; see the ticket 24 classify result)
**Plans:** 1/1 plans executed

Plans:
- [x] 15-01-PLAN.md — Tracer: result title links to /meetings/<id>#t-<seconds>, first utterance of each second gets the id, CSS :target highlight; then scenario 00:01:02, two lines of one meeting, empty cases and quoted id; then phase gate and PR screenshots

### Phase 16: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)

**Goal:** UI pull requests in this repo show the change (PRC-001): a PR template with a "Screenshots / video" section, a CI check that fails a UI PR (by changed path) whose description has no image or video, and one CLAUDE.md rule for agents
**Requirements**: PRC-001
**Depends on:** Phase 11
**Plans:** 1/1 plans executed

Plans:
- [x] 16-01-PLAN.md — PR media check end to end (script, workflow, tests), hostile and tricky PR cases, PR template and CLAUDE.md rule

### Phase 17: Meeting page: /meetings/<id> (ticket 23, WEB-002)

**Goal:** A user opens `/meetings/<id>` and sees the meeting title and every utterance with speaker and time, in order, as WEB-002 specifies (openspec/changes/add-web-ui/specs/web/spec.md). The page reuses the API-002 meeting lookup (Phase 12); an unknown id gives a 404 page.
**Requirements**: WEB-002
**Depends on:** Phase 12
**Plans:** 1/1 plans executed

Plans:
- [x] 17-01-PLAN.md — Tracer: /meetings/{id} page from the shared API-002 lookup (title, every utterance with speaker and hh:mm:ss, in order); then HTML 404 and 503 pages; then escaping, title fallback, order, same-second and empty-meeting proofs

### Phase 18: Move page rendering out of api.py into web.py (ticket 28)

**Goal:** The search page and meeting page routes and their HTML rendering live in src/mnv/web.py. The JSON routes stay in src/mnv/api.py, one app serves both, and every response stays byte-identical. The PRC-001 media check then sees page changes as UI changes.
**Requirements**: none new (refactor with no behaviour change; the moved pages keep WEB-001, WEB-002 and WEB-003, and the move lets the PRC-001 media check see page changes)
**Depends on:** Phase 17
**Plans:** 1/1 plans executed

Plans:
- [x] 18-01-PLAN.md — Layout test (red on base), page routes and search page rendering move into web.py at their base route positions, 44-response byte-identical proof against 2b024a6 (incl. /openapi.json), PR screenshots + PRC-001 check

### Phase 19: mnv serve: run the web app locally (ticket 29)

**Goal:** `mnv serve [--host 127.0.0.1] [--port 8000]` runs the existing FastAPI app (`mnv.api.create_app`, saved index in ./index) with uvicorn, so the API-001, API-002 and WEB-001..003 pages can be used from the repo. Adds uvicorn to pyproject.toml and uv.lock. Scope and checks: ticket 29.
**Requirements**: none new (ticket 29 is a tooling follow-up to #22; it serves API-001, API-002, WEB-001..003 from openspec/changes/add-web-ui)
**Depends on:** Phase 17
**Plans:** 1/1 plans executed

Plans:
- [x] 19-01-PLAN.md — Tracer: uvicorn declared and locked, `mnv serve` builds the app from ./index and calls uvicorn.run on 127.0.0.1:8000 (one faked-uvicorn test); then the --host/--port override case; then the phase gate (suite, ruff, lock, no other changes) and an optional live check stopped by its exact PID
