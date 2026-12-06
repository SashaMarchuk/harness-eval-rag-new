# Phase 14: Search page (ticket 22, WEB-001) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 14-search-page-ticket-22-web-001
**Mode:** `--auto` in an unattended harness run. Nobody answered questions. Points that no source settles were left open for a person; they were not auto-selected.
**Areas discussed:** Requirement status and fields, Values shown, Data source and app, Index errors, Empty query

---

## Requirement status and fields

| Option | Description | Selected |
|--------|-------------|----------|
| WEB-001 fields | meeting title, speaker, time, snippet | ✓ |
| Ticket fields | meeting, speaker, time | |

**Choice:** WEB-001 fields. Source: WEB-001 overrides the ticket text (CLAUDE.md).

## Values shown

| Option | Description | Selected |
|--------|-------------|----------|
| Reuse CLI rules | `format_time`, `make_snippet`, `speakers[0]`, 5 results | ✓ |
| New rules for the page | | |

**Choice:** reuse. Source: SRCH-001, Phase 10 decision, ticket 20 comment 6 (default k 5).

## Data source and app

| Option | Description | Selected |
|--------|-------------|----------|
| Wait for ticket 20, build on its app | `[auto]` recommended | open |
| Own FastAPI app, server-side `search()` | adds a backend against the brief | open |
| Static page calling `/api/search`, mocked in tests | | open |

**Choice:** none. It decides the order of tickets 20 and 22 → a person decides.

## Index missing or damaged

| Option | Description | Selected |
|--------|-------------|----------|
| Short "run `mnv index`" message, HTTP 503 | `[auto]` recommended | open |
| Same message, HTTP 200 | | open |
| Generic "not available" message | | open |

**Choice:** none. WEB-001 is silent; it changes what the user sees.

## Empty query

| Option | Description | Selected |
|--------|-------------|----------|
| `required` in the browser, plain page on the server | `[auto]` recommended | open |
| Plain page, no message | | open |
| "Enter a query" message | | open |

**Choice:** none. WEB-001 is silent; it changes what the user sees.

## Claude's Discretion

- Form `GET /?q=` with server rendering versus light JavaScript, within the OPEN-1 reading.
- Markup, minimal styling, test layout.

## Deferred Ideas

None.


---

## Update 2026-12-06: answers from a person (ticket 22 comment 6, SashaMarchuk)

| Point | Answer | Source |
|-------|--------|--------|
| OPEN-1 data source and app | Ticket 20 is merged; add the page to its FastAPI app, reuse its search code; no second app, no mocks | comment 6 answer 1 |
| OPEN-2 index missing or damaged | Short "run `mnv index`" message, HTTP 503, same as the API | comment 6 answer 2 |
| OPEN-3 empty or blank query | Plain page with search box, no message, HTTP 200 | comment 6 answer 3 |
| No match text | `No matches found.` | comment 6 answer 3, WEB-001 |
| Links to meeting view | Not in scope (WEB-003, ticket 24) | comment 6 |
| Screenshot in PR | Required | comment 6, PRC-001 |
