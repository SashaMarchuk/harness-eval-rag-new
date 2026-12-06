# Phase 13: Search API (ticket 20, API-001) - Research

**Researched:** 2026-12-06
**Domain:** Small FastAPI JSON endpoint over an existing local BM25 index (Python 3.11+, uv)
**Confidence:** HIGH (the design below was prototyped and run in a scratch copy outside the repo; see Sources)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
(CONTEXT.md "## Implementation Decisions", copied verbatim)

Each decision names its source. `[auto]` marks a point that GSD `--auto` mode would settle by its recommended option. The harness grill rules override that: a point that changes what the client gets and that no source settles is left open for a person.

### Response shape
- **D-01:** Each result carries the six fields that API-001 names: meeting id, meeting title, speaker, start time in seconds, `hh:mm:ss` time and snippet. The ticket and assumption 4 list only four fields (meeting, speaker, time, snippet). API-001 wins (CLAUDE.md: requirement text lives only in `openspec/`). Source: API-001.
- **D-02:** The response top level is a JSON list of result objects. Source: ticket 20 assumption 4. API-001 says "JSON with a list of results" and does not contradict it.
- **D-03:** A valid query with no matches returns HTTP 200 and an empty list. Source: ticket 20 assumption 5. This matches SRCH-001: no match is not an error (`openspec/specs/search/spec.md`).
- **D-04:** Speaker, time and snippet values reuse the CLI rules: the speaker is `speakers[0]` of the chunk, the time comes from `format_time`, and the snippet comes from `make_snippet` (160 characters). Source: SRCH-001 and the Phase 10 decision in `.planning/STATE.md`.

### Query validation
- **D-05:** A missing, empty or whitespace-only `q` returns HTTP 400. Source: API-001 ("A missing or empty `q` SHALL return HTTP 400") and assumption 2 (whitespace-only counts as empty). FastAPI returns 422 by default for a missing required parameter, so the 400 must be coded on purpose.
- **D-06:** The default `k` is 5, the same as the CLI's `MAX_RESULTS`. Source: assumption 3 ("otherwise a sensible default is chosen") and `src/mnv/search.py`.

### Index and meeting title
- **D-07:** Results come from the saved index in `DEFAULT_INDEX_DIR` (`index/`), through the existing `load_index` and `search`. Source: API-001 ("from the saved index") and IDX-001 (`openspec/specs/index/spec.md`).
- **D-08:** The meeting title must therefore be stored in the saved index. Today `build_index` keeps only `chunks`, `file` and `meeting_id` per meeting, and the bare file name does not let the API re-read the transcript. This phase extends the saved index with the title from `Transcript.title`, because ticket 20 implements API-001 and API-001 requires the title from the saved index. Reading the title from the transcript folder at request time was rejected: then the title would not come from the saved index. Source: API-001 and ING-001 (`openspec/specs/ingest/spec.md`). How to version the format (FORMAT_VERSION) and how to treat an index built before this change: Claude's discretion for the planner, within IDX-001 (building twice gives the same ranking). — **Reversibility:** costly — indexes saved before the change lack the title and must be rebuilt with `mnv index`.

### Settled by a person (ticket 20, comment 6 by SashaMarchuk, who has write access)
These three points were open after classification: API-001 and the other sources did not settle them. The ticket owner answered them. They are locked.
- **D-09 (was OPEN-1): Title of a meeting that has none.** The title field carries the meeting id, for example `2026-11-17-incident-retro` for the `.vtt` sample. The title is never `null` and never an empty string. Source: ticket 20 comment 6, answer (1). Context: API-001 requires a title field; ING-002 (`.vtt`) gives no title.
- **D-10 (was OPEN-2): Range of k.** `k` defaults to 5 (confirms D-06) and may be 1 to 20. Any other value (0, a negative number, above 20, not an integer) returns HTTP 400 with a short message, the same as an empty `q`. Not FastAPI's 422, and no clamping. Source: ticket 20 comment 6, answer (2). Consequence: `search()` needs a result-limit parameter so the API can return up to 20; the CLI keeps at most 5 results (SRCH-001, `MAX_RESULTS`). FastAPI's default 422 for a bad `int` parameter must be turned into 400 on purpose (like D-05).
- **D-11 (was OPEN-3): Missing or damaged index.** The app still starts without a readable index. `/api/search` then returns HTTP 503 with a short message that tells the user to run `mnv index`. The error contains no transcript text. Source: ticket 20 comment 6, answer (3). Note for the planner: the existing `SearchError` messages already name `mnv index`, but the "cannot read" message embeds the OS error text; the API message must stay short and must not carry transcript content. The index is therefore loaded per request or lazily, not required at startup.

### Claude's Discretion
- JSON key names. The `Hit` field names (`meeting_id`, `speaker`, `start_seconds`, `snippet`) are the precedent.
- Module layout, for example `src/mnv/api.py`, and how the app finds the index directory in tests.
- Adding `fastapi` as a runtime dependency, and a test client such as `httpx` as a dev dependency. The ticket names FastAPI. CLAUDE.md allows this: no network calls and no API keys.

### Deferred Ideas (OUT OF SCOPE)
None. The discussion stayed within the phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| API-001 | `GET /api/search?q=<query>&k=<n>` returns JSON list of results (meeting id, title, speaker, start seconds, `hh:mm:ss`, snippet) from the saved index; missing/empty `q` returns 400. Full text: `openspec/changes/add-web-ui/specs/api/spec.md` | App factory + manual `str \| None` validation (Pattern 1); title stored in index, FORMAT_VERSION 2 (Pattern 2); `search(..., limit)` (Pattern 3); per-request load and 503 mapping (Pattern 4); test map in Validation Architecture |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings (at runtime and in tests). [VERIFIED: CLAUDE.md Rules]
- Every change comes with tests. Never skip or weaken a test. Do only what the ticket asks; extra ideas go in a new ticket.
- Requirement text lives only in `openspec/`; GSD never edits `openspec/`. Do not restate requirements elsewhere.
- Commands: install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`.
- PRs and code comments in English.
- Implement only through GSD. After the milestone's PR is merged: `openspec archive <id> --yes` (not part of this phase).
- `<canonical_refs>` for plan-phase must list `openspec/changes/add-web-ui/proposal.md`, `specs/api/spec.md` (and the other delta specs) plus `openspec/specs/{search,index,ingest}/spec.md`.

## Summary

The phase is small: one new module (`src/mnv/api.py`), a `limit` parameter on `search()`, a `title` per meeting in the saved index with `FORMAT_VERSION` 1 to 2, and two new dependencies. The existing `load_index`, `search`, `format_time` and `make_snippet` do almost all the work. I prototyped the whole design in a scratch copy of the repo (outside the worktree; the worktree is untouched). With that prototype, the new API tests (26 cases, including damaged-index shapes) pass and `ruff` is clean on `src/`. The full suite in the scratch copy (with `.github` copied) gave 3 failed, 181 passed; the 3 failures are the old-shape asserts listed in Pitfall 1.

Three facts the plan must absorb. (1) `fastapi` is NOT in the local uv cache, so `uv add fastapi` needs network access to PyPI once (online it resolved and locked in under a second; the other packages are cached). (2) Three existing tests assert the old shape and must be updated, not weakened: `tests/test_console_script.py:23` (`dependencies == []`), and `tests/test_index.py:74-77` and `:85`/`:90` (meeting rows and `version == 1`). (3) With Starlette 1.10 the dev test client should be `httpx2`, not `httpx`; `httpx` still works but prints a `StarletteDeprecationWarning`.

**Primary recommendation:** Add `src/mnv/api.py` with `create_app(index_dir=DEFAULT_INDEX_DIR)`; declare `q` and `k` as `str | None` and validate by hand (400); load the index inside each request and map any load or structure failure (including an old version) to one fixed 503 message; store the raw `title` per meeting row (FORMAT_VERSION 2) and apply `title or meeting_id` at response time; add `limit: int = MAX_RESULTS` to `search()`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Query/`k` validation (400) | API / Backend | — | Parameter rules are request-level; the CLI has no `k`. |
| BM25 ranking, `limit` | Core library (`mnv.search`) | — | Existing pure function; API only passes `limit`. |
| Meeting title storage | Index build (`mnv.index`) | Database / Storage (`index.json`) | D-08: title comes from the saved index, written at build time. |
| Title fallback (`title or meeting_id`) | API / Backend | — | Response-shaping rule (D-09); keeps the index honest (null for `.vtt`). |
| Index loading, 503 mapping | API / Backend | Database / Storage | Per-request read of `index/index.json`; errors translated to a fixed message. |
| Rendering results | Browser / Client | — | Out of scope (WEB-001). |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi `[WARNING: flagged as suspicious by the legitimacy check (too-new latest release, no download data); verify before using.]` | 0.165.2 (PyPI, released 2026-12-05, requires Python >=3.11) | The web framework named by ticket 20 and the proposal | [CITED: https://pypi.org/pypi/fastapi/json] [CITED: openspec/changes/add-web-ui/proposal.md "A small FastAPI app"]. Not tagged `[VERIFIED: registry]` because the legitimacy check returned SUS, not OK. |

Transitive packages pulled in by `uv add fastapi` (resolved in the scratch copy, all lock entries): `starlette 1.10.0`, `pydantic 2.14.4`, `pydantic-core 2.50.5`, `anyio 4.16.0`, `idna 3.21`, `typing-extensions 4.16.0`, `typing-inspection 0.4.5`, `annotated-types 0.8.0`, `annotated-doc 0.0.7`, `opentelemetry-api 1.46.1`. [VERIFIED: `uv add fastapi` output in scratch copy]

### Supporting (dev group)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx2 `[WARNING: flagged as suspicious by the legitimacy check (too-new, no download data); verify before using.]` | 2.18.0 (cached: 2.16.2, 2.17.0, 2.17.1, 2.18.0) | Backend of `fastapi.testclient.TestClient` | Tests. Starlette 1.10 imports `httpx2` first and warns when it falls back to `httpx`. |

[VERIFIED: read `starlette/testclient.py` lines 24-43 in the uv cache archive]. Quoted: `import httpx2 as httpx` ... `"Using \`httpx\` with \`starlette.testclient\` is deprecated; install \`httpx2\` instead."` The FastAPI docs page still says "To use `TestClient`, first install httpx" [CITED: https://fastapi.tiangolo.com/tutorial/testing/], so the docs lag the installed code. Both work; I ran the API tests (23 cases at that time) against both. `httpx` (0.29.0) passes with 1 warning, `httpx2` passes with none. [VERIFIED: ran in scratch copies]

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `httpx2` | `httpx` (0.28.1 is in the uv cache; 0.29.0 is latest) | Works, but one deprecation warning per test run. Pick `httpx2`. |
| Manual `str \| None` validation | `Query(ge=1, le=20)` plus a `RequestValidationError` handler returning 400 | The handler works (documented, [CITED: https://fastapi.tiangolo.com/tutorial/handling-errors/]) but it turns every validation error into 400 app-wide and the handler must avoid echoing `exc.errors()` input. Manual validation is shorter and keeps all messages fixed. |
| uvicorn + `mnv serve` | (none in this phase) | See Open Questions: no ASGI server is installed by `fastapi` alone. |

**Installation (run once, with network; do not hand-edit `pyproject.toml` or `uv.lock`):**
```bash
# [WARNING: fastapi and httpx2 are flagged as suspicious; planner adds checkpoint:human-verify before this step]
uv add fastapi          # writes dependencies = ["fastapi>=0.165.2"] and updates uv.lock
uv add --dev httpx2     # writes dev group entry "httpx2>=2.18.0" and updates uv.lock
uv sync --locked        # same command CI runs; must succeed
```
[VERIFIED: ran the same two `uv add` commands in a scratch copy; resulting pyproject entries as quoted]

**Offline status:** `uv pip install --offline fastapi` fails: "Because fastapi was not found in the cache and you require fastapi". `httpx`, `starlette`, `pydantic`, `anyio`, `httpx2` resolve offline. [VERIFIED: uv commands run in this session] `uv add --dry-run` does not exist in uv 0.13.8 ("unexpected argument '--dry-run'"). If the executor has no network, `uv add fastapi` cannot succeed: stop and ask (this is a blocker, not something to hand-write into `uv.lock`).

## Package Legitimacy Audit

Ran `gsd_run query package-legitimacy check --ecosystem pypi fastapi httpx2 httpx starlette uvicorn`. The seam returned `SUS` for every package, including `starlette`, with reasons `too-new` and/or `unknown-downloads` (it has no download data for PyPI). `too-new` is a real signal for `fastapi` (latest release is one day old) and for `httpx2` (latest release two days old, package first published 2026-05-11). The missing download data is a tool gap. The independent signals in the table (multi-year history, large downloads, named in Starlette's own source) lower the risk but do not turn SUS into OK, so the human-verify checkpoint stays.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| fastapi | PyPI | first release 2018-12-08, 373 releases | 135.8M/week (pypistats) | github.com/fastapi/fastapi | SUS (seam: too-new latest release, unknown-downloads) | Flagged. Approved by the ticket (named FastAPI); planner adds `checkpoint:human-verify` before install. |
| httpx2 | PyPI | first release 2026-05-11, 28 releases | 127.7M/week (pypistats) | github.com/pydantic/httpx2 | SUS (seam: too-new, unknown-downloads) | Flagged. Named by Starlette's own TestClient and by FastAPI's extras. Planner adds `checkpoint:human-verify`. Fallback: `httpx` (SUS too, same reasons). |

**Packages removed due to SLOP verdict:** none
**Packages flagged as suspicious (SUS):** fastapi, httpx2. PyPI has no install-time `postinstall` hook concept (the seam reports `postinstall: null`).

Download counts: [CITED: https://pypistats.org/api/packages/fastapi/recent, .../httpx2/recent]. Source repos and release dates: [VERIFIED: PyPI JSON]. Package names were also confirmed in the FastAPI docs (fastapi, httpx) and the installed Starlette source (httpx2), not only by registry existence.

## Architecture Patterns

### System Architecture Diagram

```
mnv index <folder>                        GET /api/search?q=..&k=..
   |                                                |
   v                                                v
read_transcript -> Transcript(title, utterances)   create_app(index_dir) -> route handler
   |                                                |
   v                                                v
chunk_utterances                          validate q (400) then k (400)   <- fixed messages
   |                                                |
   v                                                v
build_index(meetings, titles)  ------>   load_index(index_dir)  (per request)
   |   adds meetings[i].title                       |  SearchError / bad version /
   v   FORMAT_VERSION = 2                           |  damaged structure -> 503 (fixed msg)
save_index -> index/index.json (atomic) ------------+
                                                    v
                                         search(index, q, limit=k) -> list[Hit]
                                                    |
                                                    v
                                  map Hit -> {meeting_id, title or meeting_id,
                                              speaker, start_seconds, time, snippet}
                                                    |
                                                    v
                                         200 + JSON list (empty list if no match)
```

### Recommended Project Structure
```
src/mnv/
├── api.py        # NEW: create_app(index_dir), parse_k, response mapping
├── index.py      # EDIT: build_index(titles=...), FORMAT_VERSION = 2, index_folder passes titles
├── search.py     # EDIT: search(index, query, limit=MAX_RESULTS)
└── cli.py        # UNCHANGED
tests/
├── test_api.py   # NEW
├── test_index.py # EDIT: 3 asserts updated (see Pitfall 1) plus new title tests
└── test_search.py# EDIT: new limit tests
```

### Pattern 1: App factory with manual validation (400, not 422)
**What:** `create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI`. `q` and `k` are declared `str | None = None`, so FastAPI can never raise its own 422 for them. The handler checks them and raises `HTTPException(400, detail=<fixed message>)`.
**When to use:** Always for this endpoint. Tests call `create_app(tmp_path / "index")`; production uses `create_app()` (default `index/` relative to the working directory). `uvicorn --factory mnv.api:create_app` works with a factory.
**Example (the exact `src/mnv/api.py` that ran in the scratch copy; 26 API tests green, ruff clean):**
```python
# Source: prototype in the scratch copy; HTTPException per
# https://fastapi.tiangolo.com/tutorial/handling-errors/
"""Search API (API-001). The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md."""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION
from mnv.search import SearchError, format_time, load_index, search

DEFAULT_K = 5
MAX_K = 20
INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"
BAD_QUERY = "q is required and must not be empty"
BAD_K = f"k must be a whole number from 1 to {MAX_K}"

_DIGITS_RE = re.compile(r"[0-9]{1,9}")


def parse_k(raw: str | None) -> int:
    if raw is None:
        return DEFAULT_K
    if _DIGITS_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise HTTPException(status_code=400, detail=BAD_K)
    return int(raw)


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    app = FastAPI(title="mnv search API")

    @app.get("/api/search")
    def api_search(q: str | None = None, k: str | None = None) -> list[dict]:
        if q is None or not q.strip():
            raise HTTPException(status_code=400, detail=BAD_QUERY)
        limit = parse_k(k)
        try:
            index = load_index(index_dir)
            if index.get("version") != FORMAT_VERSION:
                raise SearchError("old format")
            titles = {m["meeting_id"]: m["title"] for m in index["meetings"]}
            hits = search(index, q, limit)
        except (SearchError, KeyError, TypeError, AttributeError, ValueError, ZeroDivisionError, IndexError):
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
        return [
            {
                "meeting_id": hit.meeting_id,
                "title": titles.get(hit.meeting_id) or hit.meeting_id,
                "speaker": hit.speaker,
                "start_seconds": hit.start_seconds,
                "time": format_time(hit.start_seconds),
                "snippet": hit.snippet,
            }
            for hit in hits
        ]

    return app
```
The long `except` line and the module docstring pass `ruff check` (the project config sets `line-length = 100` but only the default rule set runs); the planner may wrap them. Keep the except tuple around load, title map and search only, not around the response mapping.

Behaviour observed in the prototype [VERIFIED: ran in scratch copy]: `q` missing, `""` or `"  "` gives 400; `k` of `0`, `21`, `-1`, `x`, empty string, `1_0`, `5.0`, ` 5` and Arabic-Indic `٥` all give 400 with `{"detail": "k must be a whole number from 1 to 20"}`; repeated parameters (`q=a&q=b`) use the last value; a no-match query gives `200 []`. Validate `q` before `k` so the order of the two checks is fixed and tested. Damaged-index shapes that gave 503 in the prototype: not JSON, `[]`, `{}`, `null`, `"x"`, `{"version":2}`, a version-1 index, a posting that points past `chunks` (`IndexError`), and chunks with `speakers: []` (`IndexError`).

### Pattern 2: Store the title in the index (FORMAT_VERSION 2)
**What:** Each meeting row gets a `"title"` key holding `Transcript.title` as read (`str` for `.txt`, `None` for `.vtt`, and possibly `""` for a `.txt` whose first line is just `#`). `FORMAT_VERSION` goes from 1 to 2.
**Why raw and not the fallback:** `parse_txt` can return `""` as the title (`lines[0][1:].strip()`), and `.vtt` always returns `None` (`Transcript(None, utterances)`). Storing the raw value keeps the index a faithful copy of ING-001/ING-002. The single place that applies D-09 is `titles.get(id) or id` in the API, which covers both `None` and `""`.
**Signature change that avoids touching call sites:** `build_index(meetings, titles: Mapping[str, str | None] | None = None)`, keyed by file name; the row gets `"title": titles.get(file_name)`. Existing two-tuple callers (`tests/test_index.py`, `tests/test_search.py`) keep working. `index_folder` fills `titles[path.name] = transcript.title` inside its existing read loop.
**Determinism (IDX-001):** the title is a pure function of the file bytes, `serialize` already uses `sort_keys=True`, so two builds stay byte-identical. The existing byte-identity tests in `tests/test_cli_index.py` keep passing unchanged. [VERIFIED: ran the full suite in the scratch copy; only the 3 expected old-shape asserts failed]
**Old indexes:** a version-1 index loads fine in `load_index` (no check there), so the CLI keeps working on it. Only the API checks `index.get("version") != FORMAT_VERSION` and answers 503 ("build it with: mnv index"). Do NOT add the version check to `load_index`: that would change CLI behaviour (the ticket says the CLI keeps its behaviour). Do NOT silently fall back to the meeting id for a v1 index: a `.txt` meeting that has a real title would show the wrong title; D-08 says old indexes must be rebuilt.
Edit locations: `FORMAT_VERSION = 1` at `src/mnv/index.py:20`; meeting row at `src/mnv/index.py:53-55`; `collected.append((path.name, chunks))` at `:156`; `index = build_index(collected)` at `:157`.

### Pattern 3: `limit` on `search()` without changing the CLI
**What:** `def search(index: dict, query: str, limit: int = MAX_RESULTS) -> list[Hit]:` and replace `[:MAX_RESULTS]` with `[:limit]` (`src/mnv/search.py:53,79`). `cli.py` calls `search(load_index(...), args.query)` and is not edited, so it still gets 5. `MAX_RESULTS = 5` stays (existing test `assert MAX_RESULTS == 5`).
The sort key is `(-score, chunk_index)`, so the first 5 results of `limit=20` equal the 5 results of the default (a prefix property worth one test). `limit` below 1 is not validated in `search()`: `[:0]` is empty and a negative value slices from the end. The API is the only caller that passes `limit` and validates 1-20 first; do not add extra guards (CLAUDE.md: touch only what is necessary).

### Pattern 4: Lazy, per-request index load
**What:** `create_app` never touches the disk. Each request calls `load_index(index_dir)`. The app therefore starts without an index, returns 503 until `mnv index` has been run, and then returns 200 without a restart (`save_index` replaces the file atomically with `os.replace`, so a request never reads a half-written file). [VERIFIED: `src/mnv/index.py:90-115`]
Cost: one JSON parse of a small file per request; acceptable for this project ("keep it small"). A cache keyed on file mtime is extra code and extra edge cases; not needed.
The relative default `Path("index")` resolves against the process working directory at request time, so a server started elsewhere gets 503. That is the same rule as the CLI.

### Pattern 5: Tests point the app at a temp dir
```python
# Source: prototype tests in the scratch copy
@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")        # real sample data, real index
    return TestClient(create_app(tmp_path / "index"))
```
No `monkeypatch.chdir`, no dependency overrides, no module-level `app`. For the "k up to 20" and "default 5" tests, build a hand-made index with 25 chunks via `build_index` + `save_index` (as `tests/test_search.py` already does with `Chunk(...)`), because the sample data has only 4 chunks.

### Anti-Patterns to Avoid
- **`q: str` or `k: int = 5` with FastAPI validation:** produces 422. Use `str | None` and validate by hand, or a custom handler.
- **`int(raw)` on unchecked text:** accepts `"1_0"`, `" 5 "`, `"+5"` and non-ASCII digits, and raises on more than 4300 digits (Pitfall 3).
- **Returning `str(exc)` from `SearchError` in the 503 body:** the "cannot read the index" message embeds the OS error and the path (`src/mnv/search.py:46`). Always use the fixed constant.
- **Loading the index at import or in a lifespan hook:** violates D-11 (app must start without an index).
- **Reading titles from the transcript folder at request time:** rejected by D-08.
- **Setting `debug=True` on `FastAPI(...)`:** would put tracebacks in 500 responses.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP routing, JSON encoding, `ensure_ascii=False` UTF-8 output | A custom WSGI/http.server handler | FastAPI | Returning `list[dict]` gives a UTF-8 JSON list; the title `Weekly sync — 2026-11-03` came back correctly in the prototype. |
| Test HTTP client | `http.client` against a live port, or sockets | `fastapi.testclient.TestClient` (needs httpx2) | In-process, no port, no network (CLAUDE.md: no network). |
| BM25 ranking, snippet, time format | New scoring in the API | `search`, `make_snippet`, `format_time` | D-04: same rules as the CLI. |
| Atomic index writes | Custom locking | Existing `save_index` | Already atomic; per-request reads are safe. |

**Key insight:** the only genuinely new logic is parameter validation, the 503 mapping and the title plumbing. Everything else is reuse.

## Runtime State Inventory

Not a rename/refactor phase, but the index format change is a data-compat concern:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Any `index/index.json` built before this change has `version: 1` and no `title`. `index/` is git-ignored (`.gitignore`: `/index/`), so none is committed. | None in code. The API returns 503 "build it with: mnv index"; the user rebuilds. State this in the plan's notes. |
| Live service config | None; no service is deployed. | None |
| OS-registered state | None | None |
| Secrets/env vars | None; no keys or env vars are introduced. | None |
| Build artifacts | `.venv` and `uv.lock` change when dependencies are added; CI runs `uv sync --locked`. | Commit the `uv.lock` produced by `uv add`; verify with `uv sync --locked`. |

## Common Pitfalls

### Pitfall 1: Three existing tests break by design
**What goes wrong:** `uv run pytest` fails after the change in exactly these places [VERIFIED: ran the suite in the scratch copy with `.github` copied: 3 failed, 181 passed]:
- `tests/test_console_script.py:23`: `assert data["project"]["dependencies"] == []`. Must become the exact new list, `== ["fastapi>=0.165.2"]` (use whatever string `uv add` wrote).
- `tests/test_index.py:74-77`: `index["meetings"] == [{"chunks": 2, "file": "a.txt", "meeting_id": "a"}, {"chunks": 1, "file": "b.vtt", "meeting_id": "b"}]`. Add `"title": None` to both dicts.
- `tests/test_index.py:85` and `:90`: `assert index["version"] == 1` and `assert saved["version"] == 1`. Change to `== 2`.
**How to avoid:** update these as exact-value changes of equal strictness (not loosened), name them in the plan and in the commit message, and add new tests for the title (so coverage grows). Do not use `FORMAT_VERSION` in place of the literal `2`; a literal catches an accidental bump.
**Warning signs:** a plan that says "no existing tests change".

### Pitfall 2: FastAPI returns 422 on its own
**What goes wrong:** `k: int = 5` makes `?k=abc` return 422 with an echo of the input. A required `q: str` returns 422 when missing.
**How to avoid:** declare both as `str | None` (Pattern 1). Test `k=abc`, `k=`, and a missing `q` and assert exactly 400.

### Pitfall 3: Huge digit strings crash `int()` into a 500
**What goes wrong:** `int("9" * 5000)` raises `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. With a plain `[0-9]+` regex the prototype returned a 500 for `k=` 5000 nines. [VERIFIED: reproduced in scratch copy]
**How to avoid:** `re.compile(r"[0-9]{1,9}")` with `fullmatch` (bounded length), then the 1-20 range check. Test `k="9" * 5000` expects 400.

### Pitfall 4: Python `int()` is too lenient for "not an integer"
**What goes wrong:** `int("1_0") == 10`, `int(" 5") == 5`, `int("+5") == 5`, `int("٥") == 5`. D-10 says a non-integer must give 400.
**How to avoid:** `[0-9]` ASCII regex (same style as `ingest.py`, which comments that `\d` also matches non-ASCII digits, `src/mnv/ingest.py:26-27`). Decision for the planner to keep: `k=` (empty) and `k=+5` give 400. These are my reading of D-10 (A1, A2).

### Pitfall 5: The 503 body leaks OS error text or transcript text
**What goes wrong:** `load_index` raises `SearchError("cannot read the index ...: {exc}")` for `OSError` (for example `index.json` is a directory: `[Errno 21] Is a directory`). Forwarding it exposes paths and OS text (D-11).
**How to avoid:** one constant message. Tests: assert the body equals `{"detail": INDEX_UNAVAILABLE}` for a missing dir, `{not json`, a directory named `index.json`, and a valid-JSON file containing a marker word like `SECRET`; assert `"Errno"`, the temp path and the marker are absent.

### Pitfall 6: Valid JSON but a damaged or foreign index gives a 500
**What goes wrong:** `load_index` only checks that the file parses. `[]`, `null`, `{}` or `{"version":2}` pass it, then `index.get`, `index["meetings"]`, or `search` (`index["params"]`, `total_length / n` with `n == 0`) raise `AttributeError`, `KeyError`, `ZeroDivisionError`.
**How to avoid:** the version check plus the narrow except tuple in Pattern 1. Parametrize the damaged shapes in tests: `[]`, `{}`, `null`, `"x"`, `{"version":2}`, a v1 index. Do not catch bare `Exception`.

### Pitfall 7: `uv add` needs the network
**What goes wrong:** fastapi is not in the uv cache; an offline `uv add` fails, and an executor may then try to hand-edit `pyproject.toml`/`uv.lock`, which breaks CI (`uv sync --locked`).
**How to avoid:** run `uv add` online; if no network, report a blocker. After adding, run `uv sync --locked`, `uv run pytest`, `uv run ruff check .`.

### Pitfall 8: Duplicate meeting ids in the title map
`titles = {m["meeting_id"]: m["title"] ...}` assumes unique ids; `index_folder` enforces this (`src/mnv/index.py:136-144`), so no extra handling is needed.

## Code Examples

### `build_index` / `index_folder` edit (prototype)
```python
# Source: prototype in the scratch copy; edit sites quoted in Pattern 2
FORMAT_VERSION = 2

def build_index(
    meetings: Sequence[tuple[str, list[Chunk]]],
    titles: Mapping[str, str | None] | None = None,
) -> dict:
    titles = titles or {}
    ...
        meeting_rows.append(
            {
                "chunks": len(chunks),
                "file": file_name,
                "meeting_id": Path(file_name).stem,
                "title": titles.get(file_name),
            }
        )
```
```python
# in index_folder, inside the existing read loop
collected.append((path.name, chunks))
titles[path.name] = transcript.title      # `titles: dict[str, str | None] = {}` before the loop
...
index = build_index(collected, titles)
```
(`from collections.abc import Mapping, Sequence` replaces the current `Sequence` import.)

### `search` edit
```python
def search(index: dict, query: str, limit: int = MAX_RESULTS) -> list[Hit]:
    """Return the best matching chunks, best first, at most ``limit``."""
    ...
    )[:limit]
```

### Response for the sample query (observed)
`GET /api/search?q=charged twice&k=1` gives HTTP 200 and:
```json
[{"meeting_id": "2026-11-03-weekly-sync", "title": "Weekly sync — 2026-11-03", "speaker": "Anna", "start_seconds": 5, "time": "00:00:05", "snippet": "Morning everyone. Three items today: ... the billing bug and the Q4 hiring plan. On onboarding, the new welcome email went out on Friday...."}]
```
[VERIFIED: prototype run]. The `.vtt` sample (`q=database connections outage`) gives `"title": "2026-11-17-incident-retro"` (D-09).
Do not add `score` to the response: API-001 names six fields (CLAUDE.md "do only what the ticket asks").

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `TestClient` on `httpx` | `TestClient` on `httpx2` (httpx kept as deprecated fallback) | Starlette 1.10 (released 2026-10-24) | Install `httpx2` as the dev dependency to avoid a deprecation warning. [VERIFIED: starlette/testclient.py in uv cache] |

**Deprecated/outdated:** the FastAPI testing tutorial still tells users to install `httpx`; it works but warns with the current Starlette.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `k=` (empty value) is "not an integer" and gets 400, not the default 5. | Pitfall 4 | A client sending `k=` would expect 5; the ticket owner might prefer that. Low impact; one test line. |
| A2 | `k=+5`, `k=05`, `k=007` handling: `+5` gets 400; `05` and `007` (digits only, up to 9) are accepted as 5 and 7. | Pattern 1 | If the owner wants strict canonical integers, change the regex to `[1-9][0-9]?`. Low. |
| A3 | Repeated `q` or `k` parameters use the last value (FastAPI behaviour for scalar params). | Pattern 1 | None for the ticket; observed, not specified. |
| A4 | A version-1 (old) index should give 503 in the API rather than serve results with title fallback. | Pattern 2 | If the owner prefers graceful degradation, the API could fall back to the meeting id for v1; D-08 says the old index "must be rebuilt", so 503 follows the locked text. |
| A5 | No ASGI server (uvicorn) or `mnv serve` command is added in this phase. | Open Questions | If the ticket owner expects the API to be launchable, the phase is incomplete without it. |
| A6 | `fastapi>=0.165.2` as the lower bound is acceptable (that is what `uv add` writes). | Standard Stack | A looser bound would let CI use older fastapi; irrelevant while `uv.lock` pins the version. |
| A7 | `uvicorn --factory mnv.api:create_app` starts the app. Never run in this session (uvicorn is not installed in the project). | Pattern 1 | Only matters for the follow-up ticket on a server command. |
| A8 | Starlette's default 500 response for an unhandled error is a bare "Internal Server Error" with no traceback when `debug` is off. | Security Domain | If wrong, an unexpected error could leak a traceback; the damaged-index tests reduce the chance of a 500. |
| A9 | Python 3.11 (the CI version) works with the same code and lock. Not run: only 3.12.16 is installed locally. Support is declared in package metadata (`requires_python >=3.11` for fastapi, starlette and httpx2), but that is a declared range, not a run. | Environment Availability | CI would fail on 3.11. Low risk; CI itself is the check. |
| A10 | The ticket text names no way to start the server. `gh issue view 20 --comments` lists scope as "FastAPI app with GET /api/search ... 400 on empty q"; no run command appears. | Open Questions | If a comment adds one, plan it. |

## Open Questions

1. **How is the API started by a person?**
   - What we know: `fastapi` alone has no server; `uvicorn` is only in `fastapi[standard]`. `uvicorn` 0.54.0/0.55.0 are in the uv cache. API-001 says the system "SHALL serve" the endpoint; ticket 20's scope and CONTEXT list no server command. The tests use `TestClient` and need no server. I read the ticket text (`gh issue view 20 --comments`): it names no run command. `create_app` should work with `uvicorn --factory mnv.api:create_app` [ASSUMED: A7].
   - What's unclear: whether the ticket owner counts "serves" as satisfied by the app object.
   - Recommendation: keep out of scope (CLAUDE.md: do only what the ticket asks; WEB-001 will need a server anyway). Plan a one-line note in the SUMMARY and raise a follow-up ticket for `mnv serve` plus `uvicorn`. Do not add uvicorn here without the owner's answer.
2. **README says "Nothing is built yet".** Not touched by this phase; no README change unless the owner asks (not required by the ticket).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Dependencies, running tests | yes | 0.13.8 | — |
| Python (project venv) | Everything | yes | 3.12.16 in `.venv`; CI uses 3.11 (not installed locally, so the prototype did not run on 3.11; see A9) | — |
| Network to PyPI | `uv add fastapi` (fastapi is not in the uv cache) | yes (this session) | — | None. If offline at execution time: blocker, ask. Do not edit `uv.lock` by hand. |
| `httpx2`, `starlette`, `pydantic`, `anyio` in uv cache | Offline resolve of everything except fastapi | yes | httpx2 2.18.0, starlette 1.10.0, pydantic 2.14.4, anyio 4.16.0 | — |
| `timeout` command | n/a | no (macOS) | — | not needed |

**Missing dependencies with no fallback:** fastapi in the offline cache (needs network once).
**Missing dependencies with fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (locked), `testpaths = ["tests"]` in `pyproject.toml` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`); lint `[tool.ruff] line-length = 100` |
| Quick run command | `uv run pytest tests/test_api.py tests/test_search.py tests/test_index.py -q` |
| Full suite command | `uv run pytest` (baseline today: 158 passed) and `uv run ruff check .` (baseline: All checks passed) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| API-001 | `GET /api/search?q=charged twice` on the sample index gives 200 and first result `meeting_id == "2026-11-03-weekly-sync"` (spec scenario) | integration (TestClient) | `uv run pytest tests/test_api.py -k scenario -q` | Wave 0 (new) |
| API-001 | Each result has exactly the six keys with right values: `meeting_id`, `title`, `speaker`, `start_seconds`, `time` (`00:00:05`), `snippet` (D-01, D-04); top level is a list (D-02) | integration | `uv run pytest tests/test_api.py -k fields -q` | Wave 0 |
| API-001 | `.txt` meeting returns its heading as title (`Weekly sync — 2026-11-03`); `.vtt` meeting returns its meeting id; empty heading `#` also returns the id (D-09) | integration + unit | `uv run pytest tests/test_api.py -k title -q` | Wave 0 |
| API-001 | Valid query with no match: 200 and `[]` (D-03) | integration | `uv run pytest tests/test_api.py -k no_match -q` | Wave 0 |
| API-001 | `q` missing, empty, whitespace-only gives 400 with fixed message (D-05) | integration, parametrized | `uv run pytest tests/test_api.py -k bad_q -q` | Wave 0 |
| API-001 | `k` default 5; `k=1` and `k=20` accepted and respected (index with 25 matching chunks); `k` of `0`, `-1`, `21`, `abc`, empty, `1_0`, `5.0`, `٥`, 5000 nines gives 400, never 422 or 500 (D-06, D-10) | integration, parametrized | `uv run pytest tests/test_api.py -k "k_" -q` | Wave 0 |
| API-001 | App starts without an index; missing dir, non-JSON, `index.json` as a directory, valid-JSON damaged shapes, and a version-1 index all give 503 with exactly the fixed message, no OS text, no path, no transcript marker (D-11, D-08) | integration, parametrized | `uv run pytest tests/test_api.py -k unavailable -q` | Wave 0 |
| API-001 | Index built after the app was created is served without restart (lazy load) | integration | `uv run pytest tests/test_api.py -k lazy -q` | Wave 0 |
| API-001 / SRCH-001 | `search(index, q, limit=7)` returns 7 of 7 matches; `limit=2` is a prefix of the default result; default stays 5 (CLI unchanged); existing `test_results_are_capped_at_max_results` and `tests/test_cli_search.py` stay green | unit | `uv run pytest tests/test_search.py tests/test_cli_search.py -q` | Edit existing file |
| API-001 / IDX-001 | Saved index has `version == 2`; each meeting row has `title` (`.txt` string, `.vtt` `None`); two builds of the sample data stay byte-identical | unit + integration | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` | Edit existing files |
| Deps | `pyproject.toml` `dependencies` equals `["fastapi>=0.165.2"]` (updated assertion) and `uv sync --locked` succeeds | unit + shell | `uv run pytest tests/test_console_script.py -q` and `uv sync --locked` | Edit existing file |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_api.py tests/test_search.py tests/test_index.py -q` and `uv run ruff check .`
- **Per wave merge:** `uv run pytest` and `uv run ruff check .`
- **Phase gate:** full suite green and `uv sync --locked` green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_api.py`: covers all API-001 rows above (new file; use the `client` fixture from Pattern 5).
- [ ] Update `tests/test_index.py:74-77, 85, 90` and `tests/test_console_script.py:23` (Pitfall 1); add title and limit tests.
- [ ] Framework install: `uv add fastapi` and `uv add --dev httpx2` (needs network); no new pytest config needed.

## Security Domain

Config: `security_enforcement: true`, `security_asvs_level: 1`, `security_block_on: high`. [VERIFIED: `.planning/config.json`]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No accounts or login (proposal non-goal). |
| V3 Session Management | no | No sessions or cookies. |
| V4 Access Control | no | Local, read-only search API; no per-user data. |
| V5 Input Validation | yes | Explicit validation of `q` (non-blank) and `k` (`[0-9]{1,9}` then 1-20); `q` is only tokenized, never executed or used as a path. |
| V6 Cryptography | no | None used. |
| V7 Error Handling | yes | Fixed 400/503 messages; no `str(exc)`, no OS text, no transcript text; `debug` left off. |
| V13 API | yes | JSON only; correct status codes; read-only `GET`. |

### Known Threat Patterns for FastAPI over a local file

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Information disclosure through error text (paths, OS errors, transcript text) | Information disclosure | Constant 503 message; tests assert absence of path, `Errno`, marker text. |
| Resource exhaustion via large `k` or huge digit string | Denial of service | `k` bounded to 20; digit string bounded to 9 chars before `int()`. |
| Unbounded `q` length (tokenizing a very long query) | Denial of service | Linear tokenizer; request size is bounded by the ASGI server. No extra limit added (not in the requirement). Residual risk: low (local tool). |
| Regex backtracking | DoS | `[0-9]{1,9}` with `fullmatch` is linear. |
| Stack traces in 500 responses | Information disclosure | Do not set `debug=True`; Starlette's default 500 is a bare "Internal Server Error". [ASSUMED: A8] |
| Transcript text rendered unescaped in a future page | XSS (WEB phases) | Out of scope here; JSON escapes control characters; the page ticket must escape on render. |

## Sources

### Primary (HIGH confidence)
- Repo files read this session: `src/mnv/search.py` (lines 14-92), `src/mnv/index.py` (lines 17-21, 46-80, 118-161), `src/mnv/ingest.py` (lines 13-48, 83-97), `src/mnv/cli.py`, `pyproject.toml`, `uv.lock`, `tests/test_index.py`, `tests/test_search.py`, `tests/test_console_script.py`, `tests/test_cli_index.py`, `.planning/config.json`, `openspec/changes/add-web-ui/specs/api/spec.md`, `openspec/specs/{index,search}/spec.md`.
  Quoted values: `FORMAT_VERSION = 1`, `INDEX_FILE = "index.json"`, `DEFAULT_INDEX_DIR = Path("index")` (`src/mnv/index.py:20-22`); `MAX_RESULTS = 5` (`src/mnv/search.py:16`); `title = lines[0][1:].strip()` and `return Transcript(None, utterances)` (`src/mnv/ingest.py:35`, `:97`); `assert data["project"]["dependencies"] == []` (`tests/test_console_script.py:23`); `assert index["version"] == 1` (`tests/test_index.py:85`); `{"chunks": 2, "file": "a.txt", "meeting_id": "a"},` (`tests/test_index.py:75`).
- `starlette/testclient.py` (starlette 1.10.0) in the uv cache, lines 24-43: httpx2 first, deprecated httpx fallback.
- PyPI JSON for fastapi 0.165.2, starlette 1.10.0, httpx 0.29.0, httpx2 2.18.0 (versions, `requires_python`, `requires_dist`, release dates).
- Scratch prototype (outside the repo, `/private/tmp/claude-501/s/533259974705/scratchpad/proj`): `uv add fastapi`, `uv add --dev httpx2`, 26 API tests and the full suite (3 expected old-shape failures), ruff clean on `src/`; the first 23 API tests also ran under `httpx` (`proj2`).

### Secondary (MEDIUM confidence)
- https://fastapi.tiangolo.com/tutorial/handling-errors/ : `RequestValidationError` handler override and `HTTPException` JSON detail.
- https://fastapi.tiangolo.com/tutorial/testing/ : says to install `httpx` (lags the installed Starlette).
- https://pypistats.org/api/packages/{fastapi,httpx2}/recent : weekly downloads.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Versions come from PyPI and a real `uv add` run; the legitimacy seam returned SUS for all packages only because it lacks download data.
- Architecture: HIGH. The whole pattern ran green in a scratch copy.
- Pitfalls: HIGH. Pitfalls 1, 3, 5, 6 were reproduced.

**Research date:** 2026-12-06
**Valid until:** 2026-12-13 (fast-moving: FastAPI, Starlette and httpx2 each released within the last 6 weeks)
