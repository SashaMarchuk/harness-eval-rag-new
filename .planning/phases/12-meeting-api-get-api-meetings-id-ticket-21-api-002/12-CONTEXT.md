# Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) - Context

**Gathered:** 2026-12-06
**Status:** Blocked: OPEN-1 and OPEN-2 need a person before planning

<domain>
## Phase Boundary

This phase delivers API-002 (Meeting endpoint): `GET /api/meetings/<id>`. The requirement text is in `openspec/changes/add-web-ui/specs/api/spec.md`; read it there. It is not restated here.

In scope: this one read-only JSON endpoint. Out of scope: API-001 search (ticket 20, phase 13), the web pages WEB-001..003, and creating, editing or paginating meetings.

</domain>

<open_questions>
## Open Questions (need a person; no decision is locked)

GSD `--auto` would pick a recommended option here. The harness rule overrides it: a point that changes what the client gets, and that no requirement settles, goes to a person. Planning must wait for these answers.

### OPEN-1: Where the endpoint gets the title and the utterances
No requirement names a source for API-002. The saved index (IDX-001, `src/mnv/index.py` `build_index`) holds merged chunks of up to 120 words. It has no title, no single utterances and no source folder; it keeps only the bare file name.
- a) Store each meeting's title and utterances in the saved index. This changes the meeting rows and maybe the version that `tests/test_index.py:74,85,90` pin (IDX-001). Old indexes need `mnv index` again. Ticket 20 (phase 13, branch t20, commit eee0ddf) already chose to store the title in the saved index for API-001, so (a) stays consistent with it. **Recommended**, but not locked.
- b) Re-read the transcript file at request time. The server then needs a configured transcripts folder, which no requirement or code provides.
- c) A mix: the index decides which ids are known, and the files give the content.
Floor from the sources under every reading: every meeting id that search returns must resolve here (API-001 plus WEB-003).

### OPEN-2: Title of a meeting that has none
ING-001 gives a title only to a `.txt` whose first line starts with `#`. ING-002 gives `.vtt` no title; `parse_vtt` returns `Transcript(None, ...)`. So the sample `2026-11-17-incident-retro` has no title, and neither does a `.txt` without a `#` line.
- a) `null`
- b) the meeting id (file name without extension)
- c) an empty string
This is the same question as ticket 20 OPEN-1 (API-001 also returns a meeting title). One answer should cover both tickets.

</open_questions>

<decisions>
## Implementation Decisions (settled by the sources)

### Response content
- **D-01:** Each utterance carries speaker, start time and text. Source: API-002; the `Utterance` dataclass in `src/mnv/ingest.py`.
- **D-02:** Order is file order for `.txt` and cue order for `.vtt`, as the readers return it. No re-sort by time. Source: ING-001 ("in file order"), ING-002 ("in cue order"); API-002 and WEB-002 say "in order". The working brief's check "utterances created out of order still come back in spoken order" cannot be written as worded, because nothing in this project creates utterances. The test should instead prove that the order matches the transcript's line or cue order.
- **D-03:** An unknown id returns HTTP 404. The body is FastAPI's default `{"detail": ...}`, because no API error format exists yet. Source: API-002 (status only).
- **D-04:** A known meeting with no utterances returns 200 and an empty list. A zero-chunk meeting keeps its row in the index (`tests/test_index.py:144`), so this holds under every OPEN-1 reading. Source: ticket assumption 5; IDX-001 behaviour.
- **D-05:** The meeting id is the transcript file name without extension. Source: ING-003.
- **D-06:** API-002 is a real requirement in OpenSpec, not only a tracking reference (ticket comment 2 is wrong on this). Source: `openspec/changes/add-web-ui/specs/api/spec.md`.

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
- `openspec/specs/index/spec.md` — IDX-001 (saved index; touched if OPEN-1 = a)
- `openspec/specs/search/spec.md` — SRCH-001 (loader and time format precedent)

### Sibling ticket
- Ticket 20, phase 13 (`.planning/phases/13-search-api-ticket-20-api-001/13-CONTEXT.md` on branch harness/20261206-021755-f575db/t20) — owns the FastAPI app; decided the title lives in the saved index.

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
