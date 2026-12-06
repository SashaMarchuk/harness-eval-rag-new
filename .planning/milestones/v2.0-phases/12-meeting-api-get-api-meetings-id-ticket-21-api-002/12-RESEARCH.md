# Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) - Research

**Researched:** 2026-12-06
**Domain:** One read-only FastAPI JSON endpoint over the saved BM25 index (Python 3.11+, uv)
**Confidence:** HIGH (the design below was prototyped in a scratch copy outside the worktree: 22 endpoint tests green, full suite shows only the 3 expected old-shape failures, `ruff check src` clean)

This file builds on the sibling research of phase 13 (ticket 20, API-001). Read it with:
`git show harness/20261206-021755-f575db/t20:.planning/phases/13-search-api-ticket-20-api-001/13-RESEARCH.md`.
Where phase 13 already verified a fact, this file cites it and does not repeat the work. Section "Phase 13 findings reused" lists what is reused.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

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

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| API-002 | `GET /api/meetings/<id>` returns the meeting title and all its utterances in order, each with speaker, start time and text; unknown id returns HTTP 404. Full text: `openspec/changes/add-web-ui/specs/api/spec.md` | Per-meeting `title` + `utterances` in the saved index, FORMAT_VERSION 2 (Pattern 1); `create_app` with one path-parameter route (Pattern 2); response keys (Pattern 3); order fixture (Pattern 4); test map in Validation Architecture |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings (at runtime and in tests). [VERIFIED: CLAUDE.md "Rules"]
- Every change comes with tests. Never skip or weaken a test. Do only what the ticket asks; extra ideas go in a new ticket.
- Requirement text lives only in `openspec/`; GSD never edits `openspec/`. Do not restate requirements elsewhere.
- Commands: install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`.
- PRs and code comments in English.
- `/gsd-plan-phase`: list `openspec/changes/add-web-ui/proposal.md`, `specs/api/spec.md` and the other delta specs in `<canonical_refs>`. Implement only through GSD. `openspec archive` happens after the milestone PR is merged (not part of this phase).
- No `.claude/skills/` or `.agents/skills/` directory exists in the worktree. [VERIFIED: `ls` returned "No such file or directory" for both]

## Summary

The phase is small: store the title and the utterance list in each saved meeting row (`FORMAT_VERSION` 1 to 2), add `src/mnv/api.py` with `create_app(index_dir)` and one route `GET /api/meetings/{meeting_id}`, and add two dependencies. No existing function needs a new behaviour; `load_index` and `format_time` are reused as they are. I prototyped all of it in a scratch copy (`uv add fastapi` and `uv add --dev httpx2` worked with network; the same versions as phase 13 resolved). The 22 endpoint tests passed, and the full suite gave 3 failed and 177 passed. The 3 failures are exactly the old-shape asserts that phase 13 also lists.

Index size on the sample data grows from 6801 to 10370 bytes (+52%, +3.5 KB), because the utterance texts duplicate the chunk texts. That is acceptable for a local tool and for the "keep it small" rule; do not try to de-duplicate (a chunk-to-utterance reference scheme would add code and risk). [VERIFIED: `wc -c` on `index/index.json` before and after in the scratch copy]

Phase 12 and phase 13 both bump `FORMAT_VERSION` to 2, both add a `title` key to meeting rows, both create `src/mnv/api.py` with `create_app(index_dir)` and both edit `pyproject.toml`, `uv.lock`, `tests/test_index.py` and `tests/test_console_script.py`. The merge will conflict in those files no matter what; the design below keeps every shared line identical to phase 13's text so each conflict resolves to "keep both".

**Primary recommendation:** Add `titles` (same name and type as phase 13) and a new `utterances` parameter to `build_index`; store `title` (raw) and `utterances` (list of `{speaker, start_seconds, text}` in reader order) per meeting row; serve `GET /api/meetings/{meeting_id}` from `load_index` per request, answering `{"meeting_id", "title" (title or meeting id), "utterances": [{"speaker","start_seconds","time","text"}]}`, `404 {"detail": "meeting not found"}` for an unknown id, and one fixed 503 for a missing, old or damaged index.

## Phase 13 findings reused (not re-researched)

All cited from the phase 13 RESEARCH.md (branch t20, commit 3830f1d) and re-confirmed here only where noted.

| Finding | Phase 13 location | Reuse in phase 12 |
|---------|-------------------|-------------------|
| `uv add fastapi` and `uv add --dev httpx2` (network once; fastapi not in the uv cache); `uv sync --locked` | "Installation", Pitfall 7 | Same commands. Re-run here: resolved `fastapi 0.165.2`, `starlette 1.10.0`, and wrote `dependencies = ["fastapi>=0.165.2"]` and dev entry `"httpx2>=2.18.0"`. [VERIFIED: ran in scratch copy] |
| Package legitimacy: `fastapi` and `httpx2` returned SUS (too-new, no download data), approved by the ticket, `checkpoint:human-verify` before install | "Package Legitimacy Audit" | Same verdicts and same checkpoint. [CITED: phase 13 RESEARCH.md] |
| `httpx2` (not `httpx`) as the TestClient backend with Starlette 1.10 | "Supporting" | Same. |
| `create_app(index_dir: Path = DEFAULT_INDEX_DIR)`, per-request `load_index`, any load or structure failure maps to one fixed 503 (`INDEX_UNAVAILABLE`), version check in the API only (not in `load_index`) | Patterns 1, 2, 4; Pitfalls 5, 6 | Same message text and same `except` tuple (minus `ZeroDivisionError`, which only `search()` can raise). |
| `FORMAT_VERSION = 2`, raw `title` per meeting row, `title or meeting_id` at response time | Pattern 2, D-09 | Same. |
| Three existing asserts must change (not weaken): `tests/test_console_script.py:23`, `tests/test_index.py:74-77`, `:85`, `:90` | Pitfall 1 | Same three places; confirmed: 3 failed, 177 passed in the scratch copy. |
| Lazy load, app starts without an index | Pattern 4 | Same. |
| No `uvicorn` / `mnv serve` in this phase | Open Question 1 | Same; out of scope here too. |

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Store title and utterances per meeting | Index build (`mnv.index`) | Database / Storage (`index/index.json`) | D-07: the saved index is the only data source; written at build time. |
| Meeting lookup by id | API / Backend | — | Linear scan of `index["meetings"]`; ids are unique (`index_folder` enforces it). |
| Title fallback (`title or meeting_id`) | API / Backend | — | D-09; index keeps the raw value (`None` for `.vtt`, possibly `""` for a bare `#`). |
| `hh:mm:ss` time | API / Backend | — | Reuse `format_time` (`src/mnv/search.py:95-99`). |
| 404 for unknown id | API / Backend | — | D-03. |
| 503 for missing, old or damaged index | API / Backend | Database / Storage | Same rule as phase 13 D-11. |
| Rendering the meeting | Browser / Client | — | WEB-002, out of scope. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi `[WARNING: flagged as suspicious by the legitimacy check (too-new latest release, no download data); verify before using.]` | 0.165.2 | The framework named by the proposal and ticket | [CITED: openspec/changes/add-web-ui/proposal.md "A small FastAPI app"]; same SUS verdict and version as phase 13 [CITED: phase 13 RESEARCH.md]. |

### Supporting (dev group)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx2 `[WARNING: flagged as suspicious by the legitimacy check (too-new, no download data); verify before using.]` | 2.18.0 | Backend of `fastapi.testclient.TestClient` | Tests. [CITED: phase 13 RESEARCH.md] |

**Installation (online, once; never hand-edit `pyproject.toml` or `uv.lock`):**
```bash
# [WARNING: fastapi and httpx2 are flagged SUS; planner adds checkpoint:human-verify before this step]
uv add fastapi
uv add --dev httpx2
uv sync --locked
```
Result observed in the scratch copy [VERIFIED: ran, then read `pyproject.toml`]:
```
dependencies = [
    "fastapi>=0.165.2",
]
dev = [
    "httpx2>=2.18.0",
    "pytest>=8",
    "ruff>=0.6",
]
```
`uv sync --locked` printed `Resolved 24 packages` and `Checked 22 packages`. Phase 13 also needs these two lines, so after the merge the two `pyproject.toml` edits are identical; `uv.lock` conflicts are resolved by re-running `uv lock` (do not merge lock text by hand).

## Package Legitimacy Audit

Not re-run: the same two packages, same ecosystem and same day as phase 13. The phase 13 audit is cited, not repeated.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| fastapi | PyPI | first release 2018-12-08 | 135.8M/week | github.com/fastapi/fastapi | SUS (too-new latest release, unknown downloads) | Flagged. Named by the ticket; planner adds `checkpoint:human-verify` before install. [CITED: phase 13 RESEARCH.md] |
| httpx2 | PyPI | first release 2026-05-11 | 127.7M/week | github.com/pydantic/httpx2 | SUS (too-new, unknown downloads) | Flagged. Named by Starlette's own TestClient. Planner adds `checkpoint:human-verify`. [CITED: phase 13 RESEARCH.md] |

**Packages removed due to SLOP verdict:** none
**Packages flagged as suspicious (SUS):** fastapi, httpx2 (planner inserts one `checkpoint:human-verify` before the install task)

## Architecture Patterns

### System Architecture Diagram

```
mnv index <folder>                                 GET /api/meetings/{meeting_id}
   |                                                      |
   v                                                      v
read_transcript -> Transcript(title, utterances)   create_app(index_dir) -> route handler
   |                    |                                  |
   v                    v                                  v
chunk_utterances   titles[file], utterances[file]    load_index(index_dir)   (per request)
   |                    |                                  |  SearchError / version != 2 /
   v                    v                                  |  missing key / bad shape -> 503 (fixed msg)
build_index(meetings, titles, utterances)                  v
   | meetings[i] += title, utterances              find row with meeting_id == path id
   v FORMAT_VERSION = 2                                    |
save_index -> index/index.json (atomic, sorted keys) -----+--- not found -> 404 {"detail": "meeting not found"}
                                                           v
                                          200 {"meeting_id", "title" (or id),
                                               "utterances": [{speaker, start_seconds, time, text}, ...]}
                                          (list order = stored order = reader order; [] if none)
```

### Recommended Project Structure
```
src/mnv/
├── api.py        # NEW: create_app(index_dir) with the meeting route (phase 13 adds the search route here)
├── index.py      # EDIT: FORMAT_VERSION = 2; build_index(meetings, titles=None, utterances=None); index_folder fills both
├── search.py     # UNCHANGED
└── cli.py        # UNCHANGED
tests/
├── test_api_meeting.py  # NEW (a separate file avoids an add/add conflict with phase 13's tests/test_api.py)
├── test_index.py        # EDIT: 3 asserts updated + new title/utterances tests
└── test_console_script.py # EDIT: line 23
```

### Pattern 1: Store title and utterances per meeting row (FORMAT_VERSION 2)
**What:** Each meeting row gets `"title"` (raw `Transcript.title`) and `"utterances"` (a list of `{"speaker", "start_seconds", "text"}` objects, in the order the reader returned them). `FORMAT_VERSION` goes 1 to 2.
**Key name and shape:**
- `title`: same name and meaning as phase 13 D-08. `str` for `.txt`, `None` for `.vtt`, `""` for a bare `#` line. [VERIFIED: `src/mnv/ingest.py:35` `title = lines[0][1:].strip()` and `:97` `return Transcript(None, utterances)`]
- `utterances`: key `utterances` on the meeting row. Each item uses the field names of the `Utterance` dataclass [VERIFIED: `src/mnv/ingest.py:13-17`: `speaker: str`, `start_seconds: int`, `text: str`], so the stored shape is the reader's shape. An object per utterance (not parallel arrays) is self-describing and costs only the key names.
**Signature that lines up with phase 13:** phase 13 uses `build_index(meetings, titles: Mapping[str, str | None] | None = None)` keyed by file name. Use the same `titles` parameter (same name, type, keying) and add a second optional `utterances: Mapping[str, Sequence[Utterance]] | None = None`, also keyed by file name. After the merge: `build_index(meetings, titles=None, utterances=None)`. Existing two-argument callers (`tests/test_index.py`, `tests/test_search.py`) keep working, and a meeting without an entry gets `"title": None` and `"utterances": []`. (My scratch prototype used one `transcripts` mapping instead; it worked, but it would not match phase 13's signature, so prefer `titles` + `utterances`.)
**Row shape after the change:**
```python
meeting_rows.append(
    {
        "chunks": len(chunks),
        "file": file_name,
        "meeting_id": Path(file_name).stem,
        "title": titles.get(file_name),
        "utterances": [
            {"speaker": u.speaker, "start_seconds": u.start_seconds, "text": u.text}
            for u in utterances.get(file_name, ())
        ],
    }
)
```
In `index_folder`, inside the existing read loop (`src/mnv/index.py:146-156`, `collected.append((path.name, chunks))` at `:156`, `index = build_index(collected)` at `:157`): set `titles[path.name] = transcript.title` and `utterances[path.name] = transcript.utterances`, and call `build_index(collected, titles, utterances)`.
**Determinism (D-10):** `serialize` uses `sort_keys=True, separators=(",", ":"), ensure_ascii=False` [VERIFIED: `src/mnv/index.py:84-86`]. Lists keep their order and dict keys are sorted, so the output is a pure function of the file bytes. In the scratch copy two builds of `data/` gave identical bytes (test `test_bytes_deterministic` passed), and the existing byte-identity tests in `tests/test_cli_index.py` (lines 58-155, 298-304) stayed green.
**All utterances, not only chunked ones:** `chunk_utterances` skips utterances with blank text (`src/mnv/chunking.py:44-46`), but both readers already drop empty-text utterances (`ingest.py:44-45` for `.txt`, `:117-118` for `.vtt`), so `Transcript.utterances` and the chunked set are the same in practice. Store `transcript.utterances` as read (API-002 says "all its utterances"); do not filter.
**Size:** 6801 bytes before, 10370 bytes after for `data/` (3 meetings, 4 chunks, 28 utterances: 13, 9 and 6). [VERIFIED: measured in scratch copy]
**Old indexes:** a version-1 index still loads in `load_index` (no version check there) so the CLI is unaffected. Only the API checks `index.get("version") != FORMAT_VERSION` and answers 503. Do not add the check to `load_index`. [CITED: phase 13 RESEARCH.md Pattern 2]

### Pattern 2: The route (path parameter, 404, 503)
**What:** `GET /api/meetings/{meeting_id}` with `meeting_id: str`. Structure mirrors phase 13's handler so the two routes sit side by side in one `create_app`.
```python
# Source: prototype in the scratch copy (22 tests green, ruff clean on src/)
"""Meeting API (API-002). The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md."""

from pathlib import Path

from fastapi import FastAPI, HTTPException

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION
from mnv.search import SearchError, format_time, load_index

INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"
MEETING_NOT_FOUND = "meeting not found"


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    app = FastAPI(title="mnv API")

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str) -> dict:
        try:
            index = load_index(index_dir)
            if index.get("version") != FORMAT_VERSION:
                raise SearchError("old format")
            row = next((m for m in index["meetings"] if m["meeting_id"] == meeting_id), None)
            if row is not None:
                title = row["title"] or row["meeting_id"]
                utterances = [
                    {
                        "speaker": u["speaker"],
                        "start_seconds": u["start_seconds"],
                        "time": format_time(int(u["start_seconds"])),
                        "text": u["text"],
                    }
                    for u in row["utterances"]
                ]
        except (SearchError, KeyError, TypeError, AttributeError, ValueError, IndexError):
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
        if row is None:
            raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)
        return {"meeting_id": meeting_id, "title": title, "utterances": utterances}

    return app
```
Notes for the planner:
- The module docstring line is over 100 characters; `ruff check` passed because the project runs only the default rule set (E501 is not in it). Wrap it if the planner prefers. [VERIFIED: `uv run ruff check src` printed "All checks passed!"; `pyproject.toml` has `[tool.ruff] line-length = 100` and no `select`]
- Keep the `except` tuple around load, lookup and response-shaping only. Phase 13's tuple also lists `ZeroDivisionError`; it is not needed here (only `search()` can raise it), so the merged file may keep either.
- `INDEX_UNAVAILABLE` text is copied from phase 13 so the merged module has one constant; on merge keep one definition.
- The 404 detail is a fixed string and does not echo the id (D-03 accepts FastAPI's default `{"detail": ...}` shape).
- Order of checks: index problems (503) win over 404. An unknown id on a missing index is 503, not 404, because the lookup cannot be trusted.
- A row without an `utterances` key (an index written by phase-13-only code, which is also version 2) gives `KeyError` and so 503 with the rebuild hint. This was tested (`{"version": 2, "meetings": [{"meeting_id": "x", "title": null}]}` gives 503). See A2 for the merge-order risk.

### Pattern 3: Response keys
Match phase 13's result keys where they overlap: `meeting_id`, `title`, `speaker`, `start_seconds`, `time` (hh:mm:ss via `format_time`).
```json
{"meeting_id": "2026-11-17-incident-retro",
 "title": "2026-11-17-incident-retro",
 "utterances": [{"speaker": "Priya", "start_seconds": 4, "time": "00:00:04",
                 "text": "This is the retro for the outage on November 15th. The API was down for 47 minutes."}]}
```
[VERIFIED: observed output in the scratch copy; `.vtt` title falls back to the meeting id (D-09)]. Utterance key names: `speaker`, `start_seconds`, `time`, `text`. The top-level `meeting_id` echo is a small discretionary addition (API-002 requires only the title and utterances); it matches API-001's result shape and costs one key. Do not add `score`, counts, or the file name.
`start_seconds` is an `int` in the saved index (reader output); `int(...)` before `format_time` mirrors `search.py:87` (`int(row["start_seconds"])`).

### Pattern 4: Order test that fails if code sorts by time (D-02)
Build a real transcript folder in `tmp_path` whose file order is not time order, run `index_folder`, then call the endpoint:
```python
"m.txt": "# T\n[00:00:30] A: third by clock\n[00:00:10] B: first by clock\n[00:00:20] C: second\n"
"v.vtt": "WEBVTT\n\n00:00:30.000 --> 00:00:31.000\n<v A>late cue\n\n00:00:05.000 --> 00:00:06.000\n<v B>early cue\n"
```
Expected (prototype, passed): `.txt` utterances `[("A", 30), ("B", 10), ("C", 20)]`; `.vtt` start times `[30, 5]`. Any `sorted(..., key=start_seconds)` anywhere (index build or endpoint) would give `[10, 20, 30]` and `[5, 30]` and fail. Use distinct speakers so the assertion is on (speaker, start) pairs, not on times alone. Also keep one assertion on the sample `data/2026-11-03-weekly-sync.txt` (13 utterances, first is Anna at 5, last is Anna at 260 `[00:04:20]`) so the real-file path is covered. The ticket's brief wording ("created out of order") cannot be tested as written (D-02); this fixture tests the closest real behaviour: output order equals transcript line or cue order.

### Path parameter behaviour (checked)
Observed with `TestClient` in the scratch copy [VERIFIED: ran, printed status and body]:

| Request | Result |
|---------|--------|
| ids with dots, spaces, `ü`, `%`, `#`, `_`, `-` (files `a.b.txt`, `weekly sync.txt`, `ü-ö.txt`, `a%b.txt`, `x#y.txt`, `A_B-1.2.txt`, URL-quoted by the client) | 200, `meeting_id` echoes the original id |
| `/api/meetings/a/b` and `/api/meetings/a%2Fb` | 404 `{"detail":"Not Found"}` (no route matches; `{meeting_id}` does not match a slash) |
| `/api/meetings/` and `/api/meetings` | 404 `{"detail":"Not Found"}` |
| `/api/meetings/..` | 404 `{"detail":"Not Found"}` (the client normalizes the path) |
| `/api/meetings/%2e%2e` | 404 `{"detail":"meeting not found"}` (a plain unknown id) |
| `/api/meetings/2026-11-03-weekly-sync.txt` (with extension) | 404 (id is the stem, D-05) |
| `/api/meetings/2026-11-03-WEEKLY-SYNC` | 404 (match is exact and case-sensitive) |

Path traversal is irrelevant: the id is never used as a path. It is only compared with the `meeting_id` strings of the saved rows (`==`). Two 404 bodies exist (`Not Found` for unrouted paths, `meeting not found` for a routed unknown id); both are FastAPI-style `{"detail": ...}` and both satisfy D-03. A meeting id may be any file stem: `index_folder` allows spaces and non-ASCII names (`src/mnv/index.py:136-144` only checks uniqueness), so do not restrict the path parameter with a regex.

### Anti-Patterns to Avoid
- **Re-reading the transcript file at request time:** rejected by D-07.
- **Sorting utterances by `start_seconds` anywhere:** violates D-02.
- **Returning `str(exc)` from `SearchError` in the 503 body:** it can contain the OS error text and path (`src/mnv/search.py:46`). Use the constant.
- **Loading the index at import or in a lifespan hook:** the app must start without an index (phase 13 D-11 pattern).
- **Storing the fallback title in the index:** store the raw value; apply `title or meeting_id` only at response time.
- **A module-level `app`:** use the factory so tests pass `tmp_path`; matches phase 13.
- **`debug=True` on `FastAPI(...)`.**

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP routing, JSON encoding, 404 body | `http.server` handler, custom JSON writer | FastAPI `@app.get` + `HTTPException` | Gives `{"detail": ...}` and UTF-8 JSON for free. |
| `hh:mm:ss` | New formatter | `format_time` from `mnv.search` | Same rule as the CLI and API-001. |
| Reading transcripts | A second parser in the API | `read_transcript` output stored at build time | D-07. |
| Index loading and error text | New loader | `load_index` + one constant 503 message | Atomic writes already guarantee a whole file on read. |
| Test HTTP client | Live server or sockets | `fastapi.testclient.TestClient` (httpx2) | In-process, no network. |

**Key insight:** the only new logic is the index row fields, the lookup, and the 503/404 mapping.

## Runtime State Inventory

Not a rename phase; the index format change is a data-compat concern.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Any `index/index.json` built before this change has `version: 1`, no `title`, no `utterances`. `index/` is git-ignored (`.gitignore` line `/index/`), so none is committed. | None in code. The API answers 503 with the `mnv index` hint; the user rebuilds (D-07). Note it in the plan. |
| Live service config | None; nothing deployed. | None |
| OS-registered state | None | None |
| Secrets/env vars | None; no keys or env vars. | None |
| Build artifacts | `uv.lock` and `.venv` change with the new dependencies; CI runs `uv sync --locked` (phase 13 Pitfall 7). | Commit the `uv.lock` written by `uv add`; run `uv sync --locked`. |

## Common Pitfalls

### Pitfall 1: Three existing tests break by design
After the change these fail (confirmed in the scratch copy: 3 failed, 177 passed):
- `tests/test_console_script.py:23` quotes `assert data["project"]["dependencies"] == []`. Change to `== ["fastapi>=0.165.2"]` (use what `uv add` wrote).
- `tests/test_index.py:74-77` quotes `{"chunks": 2, "file": "a.txt", "meeting_id": "a"},` and `{"chunks": 1, "file": "b.vtt", "meeting_id": "b"},`. With no titles or utterances passed, each row now also has `"title": None, "utterances": []`. Update both dicts (same strictness: exact equality).
- `tests/test_index.py:85` and `:90` quote `assert index["version"] == 1` and `assert saved["version"] == 1`. Change both to the literal `2` (not `FORMAT_VERSION`, so an accidental bump is caught).
Name these three in the plan and the commit message. Add new tests so coverage grows. [VERIFIED: file lines read this session]

### Pitfall 2: Version 2 means two things after the merge
Phase 13 alone writes v2 rows with `title` but no `utterances`; phase 12 alone writes v2 rows with both. If phase 13 is merged first and someone built an index with that code, the version check passes but `utterances` is missing. This phase handles it (missing key gives 503, tested). The plan must not rely on the version number alone. See A2.

### Pitfall 3: Valid JSON but a damaged row gives a 500
`load_index` only checks that the file parses. `[]`, `{}`, `null`, `"meetings": [null]`, or `"utterances": [1]` raise `AttributeError`, `KeyError` or `TypeError` in the handler. The narrow `except` tuple turns them into 503. Parametrize these shapes in a test (prototype: `[]`, `{}`, `null`, `{"version":2}`, `meetings:[null]`, `utterances:[1]` all gave 503). Do not catch bare `Exception`.

### Pitfall 4: Whole-test-file add/add conflict
Phase 13 creates `tests/test_api.py`. Use `tests/test_api_meeting.py` here so the two test files do not collide; `src/mnv/api.py` still collides (add/add) and the resolution is to keep both routes inside one `create_app` and one set of imports and constants.

### Pitfall 5: An empty-utterance meeting needs another meeting in the folder
`index_folder` raises `IndexBuildError` when the whole index has zero chunks (`src/mnv/index.py:158-159`). A test for D-04 needs a second `.txt` with real utterances in the folder, as `tests/test_index.py:131-147` does (`b.txt` with only `# Title only`). The prototype used `e.txt` (`# Only title`) next to `a.txt`; the endpoint returned `{"meeting_id":"e","title":"Only title","utterances":[]}` with 200.

### Pitfall 6: `uv add` needs the network
Same as phase 13: fastapi is not in the uv cache. If the executor is offline it is a blocker; do not hand-edit `uv.lock`.

## Code Examples

### `index_folder` edit (shape; line numbers from `src/mnv/index.py` today)
```python
# before the loop at :146
collected = []
titles: dict[str, str | None] = {}
utterances: dict[str, list[Utterance]] = {}
# inside the loop, after collected.append((path.name, chunks)) at :156
titles[path.name] = transcript.title
utterances[path.name] = transcript.utterances
# at :157
index = build_index(collected, titles, utterances)
```
Imports: `from collections.abc import Mapping, Sequence` and `from mnv.ingest import Utterance, read_transcript`.

### Test client fixture (same as phase 13 Pattern 5)
```python
@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))
```
`DATA_DIR = Path(__file__).resolve().parent.parent / "data"` as in `tests/test_search.py:22`.

### Sample response for the spec scenario
`GET /api/meetings/no-such-meeting` gives 404 `{"detail":"meeting not found"}`. [VERIFIED: prototype run]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `TestClient` on `httpx` | `TestClient` on `httpx2` | Starlette 1.10 | Install `httpx2` as dev dependency. [CITED: phase 13 RESEARCH.md] |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The response includes a top-level `meeting_id` and a per-utterance `time` (`hh:mm:ss`) in addition to the keys API-002 names. | Pattern 3 | If the owner wants strictly `title` + `utterances` with `speaker`, `start_seconds`, `text`, drop two keys; WEB-002 would then format time itself. Low. |
| A2 | `FORMAT_VERSION = 2` (the same number as phase 13) is right for this lane. If phase 13 merges to main first, an index built by that code has version 2 but no `utterances`; the API answers 503 for it. | Pattern 1, Pitfall 2 | If the owner wants a clean version split, bump to 3 at merge time and change the literal in the updated tests (one place each). Low; discretion per CONTEXT D-08. |
| A3 | No `uvicorn` or `mnv serve` command is added in this phase (same as phase 13 A5). | Open Questions | The endpoint can only be used through `TestClient` until a follow-up ticket. |
| A4 | The 404 detail text `meeting not found` (fixed, no id echoed). | Pattern 2 | None for D-03 (status only is specified); text is free. |
| A5 | Python 3.11 (CI) behaves like the local 3.12 run; only 3.12 was run here. | Environment Availability | CI would fail on 3.11. Low; nothing version-specific is used. |

## Open Questions

1. **Which lane merges first, and which `FORMAT_VERSION` do the merged branches use?**
   - What we know: both lanes set it to 2; phase 13 rows carry `title` only, phase 12 rows carry `title` and `utterances`.
   - What's unclear: merge order.
   - Recommendation: keep 2 in both lanes (identical lines merge without a conflict); the 503-on-missing-key rule makes a half-built v2 index safe. Raise to the owner only if they want a stricter version split.
2. **How is the API started by a person?** Same as phase 13 Open Question 1: out of scope; planner notes it in the SUMMARY.
3. **README says "Nothing is built yet".** Not touched; the ticket does not ask for it.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Dependencies, tests | yes | 0.13.8 (per phase 13; `uv add` worked here) | — |
| Python | Everything | yes | 3.12 in `.venv`; CI uses 3.11 (not run here) | — |
| Network to PyPI | `uv add fastapi` (not in the uv cache) | yes (this session) | — | None. If offline at execution time: blocker; never hand-edit `uv.lock`. |

**Missing dependencies with no fallback:** fastapi in the offline cache (network needed once).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (locked), `testpaths = ["tests"]` in `pyproject.toml` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`); `[tool.ruff] line-length = 100` |
| Quick run command | `uv run pytest tests/test_api_meeting.py tests/test_index.py -q` |
| Full suite command | `uv run pytest` and `uv run ruff check .` (baseline per phase 13: 158 passed, ruff clean) |

### Phase Requirements to Test Map
| Req ID | Behavior (ticket check) | Test Type | Automated Command | File Exists? |
|--------|-------------------------|-----------|-------------------|-------------|
| API-002 | Known meeting: 200, title `Weekly sync — 2026-11-03`, all 13 utterances, each with exactly `speaker`, `start_seconds`, `time`, `text`; first is Anna / 5 / `00:00:05`; top-level keys exactly `meeting_id`, `title`, `utterances` | integration (TestClient on sample index) | `uv run pytest tests/test_api_meeting.py -k known -q` | Wave 0 (new) |
| API-002 | `.vtt` meeting: 200, title equals the meeting id (D-09), first utterance Priya / 4, count 6 | integration | `uv run pytest tests/test_api_meeting.py -k vtt -q` | Wave 0 |
| API-002 | Order preserved (D-02): file `m.txt` with starts 30, 10, 20 returns 30, 10, 20; `.vtt` with starts 30, 5 returns 30, 5; fails if anything sorts by time | integration | `uv run pytest tests/test_api_meeting.py -k order -q` | Wave 0 |
| API-002 | Unknown id: 404, body `{"detail": "meeting not found"}` (scenario `no-such-meeting`); also id with extension, wrong case, unrouted paths 404 | integration, parametrized | `uv run pytest tests/test_api_meeting.py -k unknown -q` | Wave 0 |
| API-002 | Empty meeting (title only): 200 and `"utterances": []` (D-04) | integration | `uv run pytest tests/test_api_meeting.py -k empty -q` | Wave 0 |
| API-002 | Missing title: `.txt` without `#` line, `.txt` with bare `#`, and `.vtt` all return the meeting id as title, never null or empty (D-09) | integration | `uv run pytest tests/test_api_meeting.py -k title -q` | Wave 0 |
| API-002 | Ids with dots, spaces, non-ASCII, `%`, `#` return 200 and echo the id | integration, parametrized | `uv run pytest tests/test_api_meeting.py -k odd_id -q` | Wave 0 |
| API-002 / D-07 | Missing dir, non-JSON, version-1 index, valid-JSON damaged shapes, and a v2 row without `utterances` all give 503 with exactly `{"detail": INDEX_UNAVAILABLE}`; no OS text, no path | integration, parametrized | `uv run pytest tests/test_api_meeting.py -k unavailable -q` | Wave 0 |
| API-002 / D-07 | App created before the index exists serves 200 after `index_folder` ran (lazy load, no restart) | integration | `uv run pytest tests/test_api_meeting.py -k lazy -q` | Wave 0 |
| IDX-001 / D-10 | Saved index has `version == 2`; each meeting row has `title` and `utterances` in order with keys `speaker`, `start_seconds`, `text`; two builds of `data/` are byte-identical | unit + integration | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` | Edit existing files |
| Deps | `pyproject.toml` `dependencies == ["fastapi>=0.165.2"]` (updated assert) and `uv sync --locked` succeeds | unit + shell | `uv run pytest tests/test_console_script.py -q` and `uv sync --locked` | Edit existing file |
| Regression | Existing suite and ruff pass (CLI search keeps at most 5 results, index command output unchanged `meetings: 3 / chunks: 4`) | full suite | `uv run pytest` and `uv run ruff check .` | Existing |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_api_meeting.py tests/test_index.py -q` and `uv run ruff check .`
- **Per wave merge:** `uv run pytest` and `uv run ruff check .`
- **Phase gate:** full suite green, ruff clean, and `uv sync --locked` green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_api_meeting.py`: all API-002 rows above (new file).
- [ ] Update `tests/test_index.py:74-77, 85, 90` and `tests/test_console_script.py:23` (Pitfall 1); add index title/utterances tests (including an assertion that utterance order in the row equals the transcript order, and that a `.vtt` row has `"title": None`).
- [ ] Dependencies: `uv add fastapi`, `uv add --dev httpx2` (network; human-verify checkpoint first).

Test hygiene notes: in test files remove unused imports (the scratch prototype left two, which `ruff check .` flagged); assert exact equality on whole bodies where the body is small; do not assert on `FORMAT_VERSION` by name.

## Security Domain

Config: `security_enforcement: true`, `security_asvs_level: 1`, `security_block_on: high`. [VERIFIED: `.planning/config.json`]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No accounts (proposal non-goal). |
| V3 Session Management | no | No sessions or cookies. |
| V4 Access Control | no | Local, read-only API; no per-user data. |
| V5 Input Validation | yes | The only input is the path id; it is compared with `==` to stored strings and never used as a path or in a query. |
| V6 Cryptography | no | None used. |
| V7 Error Handling | yes | Fixed 404 and 503 messages; no `str(exc)`, no OS text, no transcript text; `debug` off. |
| V13 API | yes | JSON only, correct status codes, read-only `GET`. |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal through the id | Tampering | Not applicable: id is never a filesystem path; `a%2Fb` and `..` return 404 (tested). |
| Information disclosure through error text | Information disclosure | Constant 503 and 404 messages; tests assert absence of `Errno` and the temp path. |
| Transcript text rendered unescaped in a future page | XSS (WEB-002) | Out of scope; JSON escapes control characters; WEB-002 must escape on render. |
| Large response for a large meeting | DoS | Accepted: local tool; no pagination (out of scope per CONTEXT). |
| Stack traces in 500 responses | Information disclosure | `debug` stays off; narrow `except` plus damaged-shape tests reduce 500s. [ASSUMED: Starlette default 500 body is bare "Internal Server Error"; phase 13 A8] |

## Sources

### Primary (HIGH confidence)
- Repo files read this session: `src/mnv/index.py` (all), `src/mnv/ingest.py` (all), `src/mnv/search.py` (all), `src/mnv/chunking.py` (all), `tests/test_index.py` (all), `tests/test_console_script.py` (all), `pyproject.toml`, `.planning/config.json`, `.planning/STATE.md`, `.planning/ROADMAP.md`, `openspec/changes/add-web-ui/specs/{api,web}/spec.md`, `openspec/specs/{ingest,index}/spec.md`, `data/*`.
  Quoted values: `FORMAT_VERSION = 1` (`src/mnv/index.py:20`); `INDEX_FILE = "index.json"`, `DEFAULT_INDEX_DIR = Path("index")` (`:21-22`); `class Utterance: speaker: str / start_seconds: int / text: str` (`src/mnv/ingest.py:13-17`); `title = lines[0][1:].strip()` (`:35`); `return Transcript(None, utterances)` (`:97`); `assert data["project"]["dependencies"] == []` (`tests/test_console_script.py:23`); `assert index["version"] == 1` (`tests/test_index.py:85`); `{"chunks": 2, "file": "a.txt", "meeting_id": "a"},` (`:75`).
- Phase 13 RESEARCH.md and CONTEXT.md on branch `harness/20261206-021755-f575db/t20` (commit 3830f1d): reused findings table above.
- Scratch prototype outside the worktree: `/private/tmp/claude-501/s/783072535402/scratchpad/proj` (`uv add fastapi`, `uv add --dev httpx2`, `index.py` edit, `api.py`, 22 endpoint tests, full suite 3 failed / 177 passed, `ruff check src` clean).

### Secondary (MEDIUM confidence)
- https://fastapi.tiangolo.com/tutorial/handling-errors/ (via phase 13): `HTTPException` returns `{"detail": ...}`.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Same packages and versions as phase 13, re-resolved with a real `uv add`.
- Architecture: HIGH. The whole pattern ran green in a scratch copy.
- Pitfalls: HIGH. Pitfalls 1, 3, 5 were reproduced.

**Research date:** 2026-12-06
**Valid until:** 2026-12-13 (FastAPI, Starlette and httpx2 each released within the last 6 weeks)
