# Mini MN Vectorization

## What this is
A local, deterministic search over meeting transcripts. It reads `.txt` and `.vtt` transcripts, chunks them with speaker and time, builds a BM25 index and answers questions with citations. Milestone 1 is the search core with a command-line search. Milestone 2 adds a small FastAPI page.

## Core value
Find the exact moment in a meeting where something was said, with a citation.

## Constraints
- Python 3.11+, uv, pytest, ruff.
- No API keys, no network calls, no embeddings.

## Current State
v1.0 Search core shipped 2026-12-06: `.txt` and `.vtt` readers, chunking with speaker and time, a saved BM25 index (`mnv index`) and a command-line search with citations (`mnv search`), with CI on every push and pull request. Its requirements are now current behaviour in `openspec/specs/`; the change is archived as `openspec/changes/archive/2026-12-06-add-search-core`. See `.planning/MILESTONES.md`.

## Current Milestone: v2.0 Web page and API
Built from `openspec/changes/add-web-ui`; see its proposal and delta specs. Phases are added per ticket.

## Context
Active OpenSpec change: openspec/changes/add-web-ui

Requirements live only in `openspec/` (see CLAUDE.md).
