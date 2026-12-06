# Phase 13: Search API (ticket 20, API-001) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 13-search-api-ticket-20-api-001
**Mode:** `--auto` in an unattended harness run. Nobody answered questions. Points that no source settles were left open for a person; they were not auto-selected.
**Update (grill step, 2026-12-06):** the open points were answered by the ticket owner in ticket 20 comment 6.
**Areas discussed:** Response shape, Query validation, Index and meeting title, Limits on k, Index errors

---

## Response shape

| Option | Description | Selected |
|--------|-------------|----------|
| Six fields (API-001) | meeting id, title, speaker, start seconds, hh:mm:ss, snippet | ✓ |
| Four fields (ticket text) | meeting, speaker, time, snippet | |

**Choice:** six fields. Source: API-001 overrides the ticket text (CLAUDE.md).

## Meeting title source

| Option | Description | Selected |
|--------|-------------|----------|
| Store the title in the saved index | Extend `build_index` meeting rows | ✓ |
| Read the transcript at request time | Needs the data folder; title not "from the saved index" | |
| Separate ticket first | Ticket 20 waits | |

**Choice:** store it in the index. Source: API-001 ("from the saved index").

## Title of a meeting without one

| Option | Description | Selected |
|--------|-------------|----------|
| Meeting id as fallback | `[auto]` recommended | ✓ (person) |
| `null` | | |
| Empty string | | |

**Choice (grill step):** meeting id. Source: ticket 20 comment 6, answer (1).

## Limits on k

| Option | Description | Selected |
|--------|-------------|----------|
| Default 5 | CLI `MAX_RESULTS`; assumption 3 | ✓ |
| Upper bound: fixed maximum / cap at 5 | | ✓ maximum 20 (person) |
| Invalid k: 400 / 422 / clamp | | ✓ 400 (person) |

**Choice:** default 5, allowed 1 to 20, anything else 400. Source: ticket 20 comment 6, answer (2).

## Index errors

| Option | Description | Selected |
|--------|-------------|----------|
| 503 + message | `[auto]` recommended | ✓ (person) |
| 500 + message | | |
| Refuse to start | | |

**Choice (grill step):** the app starts; `/api/search` returns 503 with a short message to run `mnv index`, no transcript text. Source: ticket 20 comment 6, answer (3).

## Claude's Discretion

JSON key names, module layout, index directory handling in tests, the FastAPI and test-client dependencies, and the index format versioning.

## Deferred Ideas

None.
