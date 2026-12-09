---
gsd_state_version: "1.0"
milestone: v5.0
milestone_name: MCP retrieval
current_phase: 29
current_phase_name: Lock down agent queries (ticket 60, MCP-004)
status: verifying
stopped_at: Completed 29-02-PLAN.md
last_updated: "2026-12-09T16:22:00.888Z"
last_activity: 2026-12-10
last_activity_desc: Completed quick task 261210-0e1
state_head: 3c9095236ba41702bfde8533af9f42403287ca5a
progress:
  total_phases: 2
  completed_phases: 0
  total_plans: 2
  completed_plans: 2
  percent: 0
---

# Project State

## Current Position

Phase: 29 (Lock down agent queries (ticket 60, MCP-004)) — IN PROGRESS
Plan: 2 of 2
Status: Phase complete — ready for verification
Last activity: 2026-12-10 - Completed quick task 261210-0e1: Repair ticket 60 query handling
Progress: [░░░░░░░░░░] 0%


## Accumulated Context

### Decisions
- Requirements in OpenSpec; GSD plans and builds (see CLAUDE.md).
- [Phase 1]: CI shape tests read the workflow as text (stdlib only); no PyYAML, pyproject.toml and uv.lock unchanged
- [Phase 1]: CI actions pinned by commit SHA; token contents: read; one job, Python 3.11, no matrix
- [Phase 02]: read_txt_dir returns list of (Path, Transcript) sorted by path; only line 1 can be the title; empty speaker/text lines skipped; .txt suffix case-sensitive; invalid UTF-8 raises
- Phase 3: `chunk_utterances` takes `meeting_id` as a string (caller uses `Path(file).stem`); no path helper. Input is a structural `UtteranceLike` protocol, so the chunker does not import the readers.
- Phase 3 Task 3 (A7): no merge or other cross-branch git write. The weekly-sync test is written only if `src/mnv/ingest.py` with the `.txt` reader is already on this branch; otherwise the SUMMARY records that, plus a read-only note on whether main has the file.
- [Phase 3]: A7 weekly-sync test not added: .txt reader (src/mnv/ingest.py) absent on this branch and on main (3663c7f); follow-up needed once ticket #2 lands.
- [Phase 07]: Fractional WebVTT cue starts are truncated to int; Utterance.start_seconds stays int
- [Phase 07]: A cue without a voice tag gets speaker Unknown and is kept (ING-002 overrides ticket wording)
- [Phase 9]: Blank check is str.strip() as first loop statement in chunk_utterances; skipped utterances dropped silently (no log, no exception); scenario test asserts chunk starts [5, 181]
- [Phase 10]: Lucene-style idf ln(1 + (N - df + 0.5) / (df + 0.5)) with saved k1 and b; MAX_RESULTS=5, SNIPPET_CHARS=160 fixed; cited speaker is speakers[0]
- [Phase 10]: mnv search: no match prints 'no matches found' with exit 0; missing, unreadable or not-JSON index is one 'mnv: error:' line with exit 1
- [Phase 11]: mnv search replaces each C0, DEL and C1 character with one space in format_hit only; stored data and Hit stay raw
- [Phase 12]: Index rows carry raw title and reader-order utterances (FORMAT_VERSION 2); API falls back to meeting id at response time; 404 fixed text; 503 fixed INDEX_UNAVAILABLE
- [Phase 13]: FORMAT_VERSION 2 stores title per meetings row; API returns 503 for other versions, CLI still reads old ones
- [Phase 13]: Title fallback to meeting id applied only in api.result_fields; test client is httpx2
- [Phase 13]: 13-02: k accepts 1 to 9 ASCII digits valued 1 to 20 (empty k and leading signs give 400, 05 is 5); checks run q, k, index
- [Phase 13]: 13-02: only SearchError and structural errors become 503 with the fixed INDEX_UNAVAILABLE text; other errors stay visible
- [Phase 17]: 17-01: meeting page shares one API-002 lookup (_load_meeting); page 404 and 503 are fixed HTML text, /api/* errors stay JSON
- [Phase 16]: A-DEL: deleted or renamed UI files make a PR a UI PR (git diff --no-renames); owner confirms on the PR
- [Phase 16]: A-WEB: web module is src/mnv/web.py or src/mnv/web/; the later web phase must keep these UI_PATH_GLOBS entries in sync
- [Phase 16]: PR media check lives in its own workflow pr-media.yml (ci.yml unchanged); UI path list only in UI_PATH_GLOBS
- [Phase 15]: Result links are /meetings/<quoted id>#t-<seconds>; the first utterance of each second gets the id; highlight is a CSS :target rule with no script
- [Phase 19]: mnv serve uses plain uvicorn (>=0.55.0, no extras) and passes app, host, port and workers=1 to uvicorn.run (empty --host and out-of-range --port are rejected, kept after code review with author approval); index path fixed to ./index
- [Phase 18]: Page routes move to web.py through register_search_page and register_meeting_page (no APIRouter), keeping app.routes flat
- [Phase 18]: Page routes registered at their base positions so /openapi.json stays byte-identical (OD-2)
- [Phase 18]: web.py imports the lookups from mnv.api at top level; create_app imports mnv.web inside the function to avoid the import cycle
- [Phase 20]: mnv search --limit is checked by an argparse type= callable before the index loads (bad value: exit 2); it uses the API k rule, 1-9 ASCII digits valued 1 to api.MAX_K, so 05 is 5 (remarks accepted by the owner on PR #39)
- [Phase 24]: The optional ISO date uses nullable VARCHAR to match the layer builder's data type.
- [Phase 24]: The closed DuckDB store is published from an adjacent private directory with a hard link that preserves an existing destination.
- [Phase 24]: Read canonical backend metadata from the selected class before constructing a backend.
- [Phase 24]: Keep the existing vector-dimension guard and batch transaction around every replacement.
- [Phase 29]: Serialize guarded calls because DuckDB shares Python UDF registrations between connections to the same database.
- [Phase 29]: Disable DuckDB progress output before locking configuration to protect MCP stdio.
- [Phase 29]: Return the measured JSON string directly so the MCP adapter can send it verbatim.
- [Phase 29]: Resolve the store's embedder alias on the guarded query connection and load the backend on its first invocation.
- [Phase 29]: Keep a single run_query registration in the server factory for ticket 59 to reuse.

### Roadmap Evolution
- Phase 1 added: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001)
- Phase 3 added: Chunking (ticket #4, ING-003)
- Phase 7 added: Read .vtt transcripts (ticket 3, ING-002)
- Phase 8 added: BM25 index and mnv index command (ticket #5, IDX-001)
- Phase 9 added: Chunking: skip utterances with empty text (ticket 7, ING-003)
- Phase 10 added: Command-line search with citations (ticket 6, SRCH-001)
- Phase 12 added: Meeting API: GET /api/meetings/<id> (ticket 21, API-002)
- Phase 13 added: Search API (ticket 20, API-001)
- Phase 14 added: Search page (ticket 22, WEB-001)
- Phase 15 added: Results open the meeting at the cited time (ticket 24, WEB-003); 12-14 are taken by tickets 21, 20, 22 in this run
- Phase 16 added: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)
- Phase 17 added: Meeting page: /meetings/<id> (ticket 23, WEB-002)
- Phase 18 added: Move page rendering out of api.py into web.py (ticket 28)
- Phase 19 added: mnv serve: run the web app locally (ticket 29)
- Phase 20 added: mnv search: --limit N option (ticket 38, SRCH-002)
- Phase 29 added: Lock down agent queries (ticket 60, MCP-004)

### Blockers/Concerns
None.

### Quick Tasks Completed

| # | Description | Date | Commit | Status | Directory |
|---|-------------|------|--------|--------|-----------|
| 261210-0e1 | Repair ticket 60 query handling | 2026-12-10 | 3c90952 | passed | [261210-0e1-repair-ticket-60-query-handling](./quick/261210-0e1-repair-ticket-60-query-handling/) |

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| verification_gaps | 01/01-VERIFICATION.md (archived v1.0) | human_needed | 2026-12-06 | v2.0 |
| verification_gaps | 07/07-VERIFICATION.md (archived v1.0) | gaps_found | 2026-12-06 | v2.0 |

## Performance Metrics

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 1 P01 | 5min | 3 tasks | 2 files |
| Phase 02 P01 | 3 min | 3 tasks | 2 files |
| Phase 3 P01 | 3 min | 3 tasks | 2 files |
| Phase 07 P01 | 5min | 3 tasks | 2 files |
| Phase 9 P01 | 3 min | 3 tasks | 2 files |
| Phase 10 P01 | 3 min | 3 tasks | 5 files |
| Phase 11 P01 | 4 min | 3 tasks | 2 files |
| Phase 12 P01 | 3 min | 2 tasks | 3 files |
| Phase 12 P02 | 10 min | 3 tasks | 4 files |
| Phase 13 P01 | 15min | 2 tasks | 7 files |
| Phase 13 P02 | 20min | 3 tasks | 4 files |
| Phase 15 P01 | 25 min | 3 tasks | 8 files |
| Phase 16 P01 | 8 min | 3 tasks | 6 files |
| Phase 17 P01 | 20 min | 3 tasks | 3 files |
| Phase 18 P01 | 3 min | 3 tasks | 5 files |
| Phase 19 P01 | 8 min | 3 tasks | 5 files |
| Phase 24 P01 | 5 min | 2 tasks | 4 files |
| Phase 24 P02 | 4 min 30 sec | 3 tasks | 4 files |
| Phase 29 P01 | 7min | 3 tasks | 2 files |
| Phase 29 P02 | 6min 44s | 2 tasks | 5 files |

## Session

**Last session:** 2026-12-09T15:27:24.314Z
**Stopped at:** Completed 29-02-PLAN.md
**Resume file:** None

## Operator Next Steps


- Map the filed tickets to GSD phases before starting the harness run.
