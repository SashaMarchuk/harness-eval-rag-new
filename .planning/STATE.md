# Project State

## Current Position

Milestone: v1.0 Search core
Phase: 3 — Chunking (ticket #4, ING-003)
Plan: 0 of 1
Status: Ready to execute
Last activity: 2026-12-06 — Phase 3 planned (1 plan, 3 tasks)

## Accumulated Context

### Decisions
- Requirements in OpenSpec; GSD plans and builds (see CLAUDE.md).
- [Phase 02]: read_txt_dir returns list of (Path, Transcript) sorted by path; only line 1 can be the title; empty speaker/text lines skipped; .txt suffix case-sensitive; invalid UTF-8 raises
- Phase 3: `chunk_utterances` takes `meeting_id` as a string (caller uses `Path(file).stem`); no path helper. Input is a structural `UtteranceLike` protocol, so the chunker does not import the readers.
- Phase 3 Task 3 (A7): no merge or other cross-branch git write. The weekly-sync test is written only if `src/mnv/ingest.py` with the `.txt` reader is already on this branch; otherwise the SUMMARY records that, plus a read-only note on whether main has the file.

### Roadmap Evolution
- Phase 3 added: Chunking (ticket #4, ING-003)

### Blockers/Concerns
None.
