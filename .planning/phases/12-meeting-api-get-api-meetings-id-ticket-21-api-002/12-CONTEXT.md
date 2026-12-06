# Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning (OPEN-1 and OPEN-2 answered by the ticket owner, ticket 21 comment 6)

<domain>
## Phase Boundary

This phase delivers API-002 (Meeting endpoint): `GET /api/meetings/<id>`. The requirement text is in `openspec/changes/add-web-ui/specs/api/spec.md`; read it there. It is not restated here.

In scope: this one read-only JSON endpoint. Out of scope: API-001 search (ticket 20, phase 13), the web pages WEB-001..003, and creating, editing or paginating meetings.

</domain>


<decisions>
## Implementation Decisions (settled by the sources)

### Response content
- **D-01:** Each utterance carries speaker, start time and text. Source: API-002; the `Utterance` dataclass in `src/mnv/ingest.py`.
- **D-02:** Order is file order for `.txt` and cue order for `.vtt`, as the readers return it. No re-sort by time. Source: ING-001 ("in file order"), ING-002 ("in cue order"); API-002 and WEB-002 say "in order". The working brief's check "utterances created out of order still come back in spoken order" cannot be written as worded, because nothing in this project creates utterances. The test should instead prove that the order matches the transcript's line or cue order.
- **D-03:** An unknown id returns HTTP 404. The body is FastAPI's default `{"detail": ...}`, because no API error format exists yet. Source: API-002 (status only).
- **D-04:** A known meeting with no utterances returns 200 and an empty list. A zero-chunk meeting keeps its row in the index (`tests/test_index.py:144`); under D-07 that row carries an empty utterance list. Source: ticket assumption 5; IDX-001 behaviour.
- **D-05:** The meeting id is the transcript file name without extension. Source: ING-003.
- **D-06:** API-002 is a real requirement in OpenSpec, not only a tracking reference (ticket comment 2 is wrong on this). Source: `openspec/changes/add-web-ui/specs/api/spec.md`.

### Data source and title (were OPEN-1 and OPEN-2)
- **D-07 (was OPEN-1): The saved index is the only data source.** `build_index` stores, per meeting row, the meeting title and all its utterances (speaker, start time, text) in order. The endpoint reads only the saved index; there is no transcripts-folder setting and no file is re-read at request time. Changing the index format is accepted; indexes saved before the change must be rebuilt with `mnv index`. Keep the change small. Source: ticket 21 comment 6, answer (1) by SashaMarchuk; API-002 (content); IDX-001 (saved index, same ranking on rebuild). — **Reversibility:** costly — old indexes need a rebuild.
- **D-08: The title field per meeting row is named `title`.** Ticket 20 (phase 13, branch t20, D-08) adds the same field to the same meeting rows. Use the same name and shape so the two lanes merge cleanly; expect a merge conflict in `src/mnv/index.py` and `tests/test_index.py` to resolve by keeping one `title` field. FORMAT_VERSION handling stays Claude's discretion, as in phase 13 D-08. Source: ticket 21 comment 6, answer (1).
- **D-09 (was OPEN-2): A meeting without a title returns its meeting id as the title.** Example: `2026-11-17-incident-retro` (the `.vtt` sample) and a `.txt` with no `#` line. The title is never `null` and never an empty string. Same rule as ticket 20 (phase 13 D-09). Source: ticket 21 comment 6, answer (2); ING-001, ING-002, ING-003 (meeting id = file name without extension).
- **D-10:** The index row must stay byte-deterministic when the new fields are added (phase 8 D-07; IDX-001 "building twice gives the same ranking").

### Claude's Discretion
- JSON key names and whether start time is also given as `hh:mm:ss`. API-001 gives both seconds and `hh:mm:ss`; matching ticket 20's result keys is preferred. `format_time` in `src/mnv/search.py` exists.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec change `add-web-ui`)
- `openspec/changes/add-web-ui/proposal.md` — why, FastAPI, non-goals (no editing, no upload)
- `openspec/changes/add-web-ui/specs/api/spec.md` — API-002 (this phase) and API-001 (sibling)
- `openspec/changes/add-web-ui/specs/web/spec.md` — WEB-002 and WEB-003, the consumers of this endpoint
- `openspec/changes/add-web-ui/specs/contributing/spec.md` — PRC-001
- `openspec/changes/add-web-ui/design.md` — does not exist for this change.

### Current behaviour
- `openspec/specs/ingest/spec.md` — ING-001, ING-002, ING-003 (title, order, meeting id)
- `openspec/specs/index/spec.md` — IDX-001 (saved index; its meeting rows change under D-07)
- `openspec/specs/search/spec.md` — SRCH-001 (loader and time format precedent)

### Sibling ticket
- Ticket 20, phase 13 (`.planning/phases/13-search-api-ticket-20-api-001/13-CONTEXT.md` on branch harness/20261206-021755-f575db/t20) — owns the FastAPI app; D-08 stores `title` in the saved index, D-09 falls back to the meeting id.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/ingest.py`: `read_transcript`, `Utterance`, `Transcript` (title may be `None`).
- `src/mnv/search.py`: `load_index` (missing or damaged index raises `SearchError`), `format_time`.
- `src/mnv/index.py`: `build_index`, `index_folder`, `FORMAT_VERSION = 1`, `DEFAULT_INDEX_DIR = index/`.

### Established Patterns
- Stdlib only so far; `pyproject.toml` has `dependencies = []`. FastAPI is new (proposal.md). `pyproject.toml` is on `autonomy.always_human_paths`.
- Index output is byte-deterministic (phase 8 D-07); any new field must keep that.

### Integration Points
- The FastAPI app comes from ticket 20 (phase 13). Neither branch has it yet. Expect a merge between the two lanes.

</code_context>

<specifics>
## Specific Ideas

- Sample scenario: `GET /api/meetings/no-such-meeting` returns 404 (API-002).

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 12-meeting-api-get-api-meetings-id-ticket-21-api-002*
*Context gathered: 2026-12-06*
