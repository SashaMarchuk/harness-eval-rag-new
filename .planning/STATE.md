---
gsd_state_version: "1.0"
milestone: v2.0
milestone_name: Web page and API
current_phase: 16
current_phase_name: "PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)"
status: executing
stopped_at: Phase 11 verified
last_updated: "2026-12-06T04:41:01.999Z"
last_activity: 2026-12-06
last_activity_desc: Milestone v2.0 started
state_head: c107ceab80884cfcdecaee55846390eb9088ef8d
progress:
  total_phases: 1
  completed_phases: 0
  total_plans: 1
  completed_plans: 0
  percent: 0
---

# Project State

## Current Position

Phase: 16 (PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)) — READY TO EXECUTE
Plan: —
Status: Ready to execute
Last activity: 2026-12-06 — Milestone v2.0 started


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

### Roadmap Evolution
- Phase 16 added: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)
- Phase 1 added: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001)
- Phase 3 added: Chunking (ticket #4, ING-003)
- Phase 7 added: Read .vtt transcripts (ticket 3, ING-002)
- Phase 8 added: BM25 index and mnv index command (ticket #5, IDX-001)
- Phase 9 added: Chunking: skip utterances with empty text (ticket 7, ING-003)
- Phase 10 added: Command-line search with citations (ticket 6, SRCH-001)

### Blockers/Concerns
None.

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

## Session

**Last session:** 2026-12-06T01:42:13.924Z
**Stopped at:** Phase 11 verified
**Resume file:** None

## Operator Next Steps

- Start the next milestone with /gsd-new-milestone
