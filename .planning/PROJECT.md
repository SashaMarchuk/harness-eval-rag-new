# Mini MN Vectorization

## What this is
A local, deterministic search over meeting transcripts. It reads `.txt` and `.vtt` transcripts, chunks them with speaker and time, builds a BM25 index and answers questions with citations. Milestone 1 built the search core with a command-line search. Milestone 2 added a small FastAPI app with a JSON API, a search page and a meeting page. Milestone 3 let the user choose how many results the command-line search shows.

## Core value
Find the exact moment in a meeting where something was said, with a citation.

## Constraints
- Python 3.11+, uv, pytest, ruff.
- No API keys, no network calls, no embeddings.

## Current State
v3.0 Search result limit shipped 2026-12-06: `mnv search "<query>" --limit N` shows at most N results, from 1 to 20. Without `--limit` it shows at most 5, as before. A bad value gives a usage error and exit code 2. Its requirement is now current behaviour in `openspec/specs/`; the change is archived as `openspec/changes/archive/2026-12-06-add-search-limit`.

v2.0 Web page and API shipped 2026-12-06: `GET /api/search` and `GET /api/meetings/<id>`, a search page at `/` and a meeting page at `/meetings/<id>` whose results open the meeting at the cited line, `mnv serve` to run the app locally, and a CI check that UI pull requests show a screenshot or video. Its change is archived as `openspec/changes/archive/2026-12-06-add-web-ui`.

v1.0 Search core shipped 2026-12-06: `.txt` and `.vtt` readers, chunking with speaker and time, a saved BM25 index (`mnv index`) and a command-line search with citations (`mnv search`), with CI on every push and pull request. Its change is archived as `openspec/changes/archive/2026-12-06-add-search-core`. See `.planning/MILESTONES.md`.

## Next Milestone
Not started. The next milestone starts from a new OpenSpec change in `openspec/changes/`.

## Context
Active OpenSpec change: none

Requirements live only in `openspec/` (see CLAUDE.md).

---
*Last updated: 2026-12-06 after v3.0 milestone*
