# Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 12-meeting-api-get-api-meetings-id-ticket-21-api-002
**Areas discussed:** Data source, Missing title, Utterance order, Error and empty cases
**Mode:** `--auto`, unattended harness run. Options a person must pick were left open in the first pass, then settled from the ticket owner's answers (ticket 21 comment 6) in the grill step.

---

## Data source (OPEN-1)

| Option | Description | Selected |
|--------|-------------|----------|
| Saved index | Store title and utterances per meeting in the index (IDX-001 change) | ✓ |
| Re-read files | Read the transcript at request time; needs a data folder setting | |
| Mix | Index lists ids, files give content | |

**Choice:** Saved index, field name `title` as in ticket 20. Answered by SashaMarchuk, ticket 21 comment 6 (1).

## Missing title (OPEN-2)

| Option | Description | Selected |
|--------|-------------|----------|
| null | No title in JSON | |
| Meeting id | Fall back to the file stem | ✓ |
| Empty string | "" | |

**Choice:** Meeting id; never null or empty. Answered by SashaMarchuk, ticket 21 comment 6 (2); same as ticket 20.

## Utterance order

| Option | Description | Selected |
|--------|-------------|----------|
| File or cue order | As the readers return it | ✓ |
| Sorted by start time | Re-sort, file order as tie-break | |

**Choice:** File or cue order. Source: ING-001, ING-002.

## Error and empty cases

| Option | Description | Selected |
|--------|-------------|----------|
| 404 with FastAPI default body; empty meeting = 200 and [] | | ✓ |

**Choice:** Source: API-002; ticket assumption 5; `tests/test_index.py:144`.

## Claude's Discretion

- JSON key names; whether start time also appears as `hh:mm:ss`.

## Deferred Ideas

None.
