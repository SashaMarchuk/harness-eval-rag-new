# Phase 18: Move page rendering out of api.py into web.py (ticket 28) - Research

**Researched:** 2026-12-06
**Domain:** Python module layout refactor in a small FastAPI app (no behaviour change)
**Confidence:** HIGH (the recommended layout was prototyped outside the repo; the 395 existing tests pass, and every response except `/openapi.json` was byte-identical to base commit 2b024a6)

<user_constraints>
## User Constraints (from CONTEXT.md)

No `18-CONTEXT.md` exists for this phase (the phase directory holds only `.gitkeep`). The constraints below come from the ticket 28 working brief and from `CLAUDE.md`. They are copied, not invented.

### Locked Decisions
- Move the HTML page routes and their rendering (search page `GET /` from WEB-001, meeting page `GET /meetings/{meeting_id}` from WEB-002) from `src/mnv/api.py` to `src/mnv/web.py`.
- Keep the JSON API routes (`/api/search`, `/api/meetings/{meeting_id}`) in `src/mnv/api.py`.
- Keep one FastAPI app. The page routes in `web.py` are served by that same app.
- No behaviour change: URLs, responses, status codes and rendered HTML stay byte-identical.
- Existing tests pass unchanged. Tests import `create_app`, `INDEX_UNAVAILABLE`, `MEETING_NOT_FOUND`, `BAD_K`, `BAD_QUERY` from `mnv.api`; these must stay importable there.
- `web.py` stays a module (not a package).
- The PR touches `src/mnv/web.py`, so the PRC-001 media check treats it as a UI PR. The PR needs a screenshot (made by the later ui-check and ship steps).
- CLAUDE.md: small and deterministic, no API keys, no network, no embeddings. Every change comes with tests; never skip or weaken a test. Do only what the ticket asks.

### Claude's Discretion
- The wiring mechanism (APIRouter included by `create_app`, or a registration function).
- How to avoid the `api.py` <-> `web.py` circular import.
- Whether and how to add a test that proves the layout, and how to prove "byte-identical".

### Deferred Ideas (OUT OF SCOPE)
- New features or UI changes.
- Any change to the media check (`.github/scripts/check_pr_media.py`).
- Any change to existing tests.
</user_constraints>

<phase_requirements>
## Phase Requirements

No new requirement IDs. The moved pages keep their requirements; the move only changes where the code lives. Full text is in `openspec/changes/add-web-ui/specs/`. GSD does not edit `openspec/`.

| ID | Description | Research Support |
|----|-------------|------------------|
| WEB-001 | Search page (`openspec/changes/add-web-ui/specs/web/spec.md`) | Route `index_page` and `_render_page`, `_render_result`, `_PAGE_STYLE`, `NO_MATCHES` move to `web.py` unchanged |
| WEB-002 | Meeting view page (same spec) | Route `meeting_page` moves to `web.py`; `render_meeting`, `render_not_found`, `render_unavailable` already live there |
| WEB-003 | Results open the meeting at the cited time (same spec) | `meeting_href` and `utterance_anchor` already live in `web.py`; `_render_result` (which calls `meeting_href`) moves next to them |
| PRC-001 | UI pull requests show the change (`openspec/changes/add-web-ui/specs/contributing/spec.md`) | `UI_PATH_GLOBS` lists `src/mnv/web.py`; after the move a page change edits that file |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Read from `./CLAUDE.md` this session. Treat as locked.
- Commands: install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`.
- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Put extra ideas in a new ticket.
- PRs and code comments in English.
- A PR that changes a page the user sees (HTML, CSS, JS, templates, static files or the module that serves them) must have a screenshot of the changed page in its description, or a short video for an interaction (PRC-001). An image committed on the PR branch and linked from the description counts. CI fails the PR otherwise (`.github/workflows/pr-media.yml`).
- Requirement text lives only in `openspec/` (`specs/` = current behaviour, `changes/<id>/` = intended change). Never restate, reword or invent requirements elsewhere. GSD never edits `openspec/`.
- Every GSD agent: the full requirement text is in the linked spec, not in REQUIREMENTS.md. Read it before planning, executing or verifying.
- `/gsd-plan-phase`: list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`. For change `add-web-ui`: `proposal.md` and the delta specs under `openspec/changes/add-web-ui/specs/` (api, web, contributing) exist; `design.md` does not (`ls openspec/changes/add-web-ui` showed `proposal.md`, `specs`, `tasks.md`).
- Implement only through GSD. After the milestone's PR is merged: `openspec archive <id> --yes` (not part of this phase).
- No project skills directory (`.claude/skills`, `.agents/skills` do not exist in the worktree).

## Summary

Today `api.py` holds both the JSON API and the whole search page (style, result and page rendering, the `GET /` route) plus the `GET /meetings/{meeting_id}` route. `web.py` holds only pure string builders for the meeting page and the result link. A PR that changes the search page therefore touches only `api.py`, which the media check does not treat as UI. The fix is to move the two page routes and the search page rendering into `web.py`.

The only real design problem is the import cycle. The page routes need the lookups that stay in `api.py` (`_search_results`, `_load_meeting`, `_INDEX_ERRORS`, `DEFAULT_K`, `INDEX_UNAVAILABLE`, `MEETING_NOT_FOUND`), and `create_app` in `api.py` must still serve the pages (tests call `create_app` from `mnv.api`). I proved by running it that two top-level imports in both directions fail with `ImportError ... partially initialized module` for either import order. The recommended layout: `web.py` imports the lookups from `mnv.api` at module top, defines `register_pages(app, index_dir)`, and `create_app` calls it through one function-level import. No new module, no argument plumbing, and the moved route bodies are a pure cut and paste (same 4-space indentation, same `@app.get` decorators).

I prototyped this in the scratchpad (outside the repo). Result: the full suite (project venv, prototype `src` on PYTHONPATH) gave 395 passed, `ruff check` was clean, `import mnv.web` and `import mnv.api` each work first in a fresh interpreter, and 38 of 40 captured responses (20 URLs, with the index present and with it missing) were byte-identical in status, content type and body. The two that differ are `/openapi.json`: FastAPI-generated, path order changes (see Pitfall 3). They are not a page or JSON API response.

**Primary recommendation:** Add `register_pages(app, index_dir)` to `web.py` (top-level `from mnv.api import ...`), call it at the end of `create_app` through a function-level import, move the search page renderers and `NO_MATCHES` with it, and add one small layout test file (`tests/test_page_layout.py`). Prove "byte-identical" with a one-off before/after snapshot, not a committed golden file.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Search page route and HTML (`GET /`) | Frontend Server (SSR, `mnv.web`) | API / Backend lookups (`mnv.api`) | Server-rendered HTML; the ticket moves it to `web.py` |
| Meeting page route and HTML (`GET /meetings/{id}`) | Frontend Server (SSR, `mnv.web`) | API / Backend lookups (`mnv.api`) | Same |
| JSON search and meeting endpoints | API / Backend (`mnv.api`) | - | Stay in `api.py` |
| Index validation, ranking, meeting lookup | API / Backend (`mnv.api`, `mnv.search`) | - | Shared by the JSON routes and the pages; stays in `api.py` (D-01 of phase 17: one data source) |
| App composition (one FastAPI app) | API / Backend (`create_app` in `mnv.api`) | `mnv.web.register_pages` | `create_app` is the one composition point tests use |

## Standard Stack

No new packages. The phase installs nothing and does not touch `pyproject.toml` or `uv.lock`.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.165.2 (installed; `pyproject.toml` has `fastapi>=0.165.2`) | App, routes, `HTMLResponse`, `HTTPException` | Already the project's framework [VERIFIED: `uv run python -c "import fastapi"` printed 0.165.2] |
| starlette | 1.10.0 (transitive) | Underlying routing | [VERIFIED: same command] |
| pytest, httpx2, ruff | from the dev group | Tests and lint | Already in `pyproject.toml` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `register_pages(app, index_dir)` | `APIRouter` from `create_page_router(index_dir)` + `app.include_router` | Idiomatic, but in the installed FastAPI `include_router` does not flatten routes: `app.routes` holds one opaque `_IncludedRouter` (observed, see Pitfall 2). A route-introspection layout test would need private attributes. `register_pages` keeps `app.routes` flat, exactly as today |
| Function-level import in `create_app` | Pass the lookups into `web.py` as arguments | Keeps `web.py` import-free of `mnv`, but needs about six parameters (3 callables or error tuples and 3 constants) and the route bodies change. More diff, more risk to byte-identical output |
| Function-level import in `create_app` | Third module (for example `mnv/lookup.py`) holding `_index_titles`, `_search_results`, `_load_meeting`, `result_fields`, the constants | Cleanest dependency graph (`api` and `web` both depend on it), but moves about 130 lines of non-page code. `api.py` must then re-export `MEETING_NOT_FOUND` (it would be unused there, so ruff F401 needs `__all__` or a noqa). Violates "do only what the ticket asks"; keep as the fallback if reviewers reject the lazy import |

**Installation:** none.

## Package Legitimacy Audit

No external packages are installed or added in this phase. Audit not applicable (no `gsd_run query package-legitimacy check` needed).

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
HTTP request
   |
   v
FastAPI app  (built once by mnv.api.create_app(index_dir))
   |
   +-- /api/search ------------+                (routes defined in mnv.api)
   +-- /api/meetings/{id} -----+--> mnv.api lookups: _search_results, _load_meeting
   |                                               |   (load_index + validation; 503/404 HTTPException)
   +-- /  (search page) -------+                   |
   +-- /meetings/{id} (page) --+--> mnv.web routes (added by register_pages(app, index_dir))
                                    |  call the same lookups (imported from mnv.api)
                                    |  catch index errors / HTTPException -> fixed HTML pages
                                    v
                                 mnv.web renderers (_render_page, render_meeting, ...) -> HTMLResponse
```

Import graph after the move (arrow = "imports"):
`mnv.web  -->  mnv.api  (top level)`   and   `mnv.api.create_app  -->  mnv.web.register_pages  (inside the function, at call time)`.
`mnv.api` has no top-level import of `mnv.web`, so there is no cycle at import time.

### Recommended Project Structure
```
src/mnv/
├── api.py   # JSON routes, index validation, lookups, constants, create_app (composition point)
└── web.py   # page renderers + register_pages(app, index_dir): GET / and GET /meetings/{id}
tests/
└── test_page_layout.py   # NEW: layout proof (see Validation Architecture)
```

### Exact move list (read from `src/mnv/api.py` this session)

Move to `web.py` verbatim:
- `_PAGE_STYLE` (api.py:159-166), `_render_result` (169-180), `_render_page` (183-206).
- `NO_MATCHES = "No matches found."` with its comment (api.py:24-25). Tests do not import it (their imports are listed below).
- Route `index_page` (api.py:262-274) and route `meeting_page` (api.py:280-289), inside `register_pages`.

Stay in `api.py`: `MEETING_NOT_FOUND`, `INDEX_UNAVAILABLE`, `DEFAULT_K`, `MAX_K`, `BAD_QUERY`, `BAD_K`, `_K_RE`, `_SURROGATE_RE`, `_INDEX_ERRORS`, `parse_k`, `result_fields`, the validators, `_index_titles`, `_search_results`, `_format_utterance`, `_load_meeting`, routes `api_search` and `api_meeting`, `create_app`.

Import changes in `api.py`: remove `from html import escape`, `from fastapi.responses import HTMLResponse`, and `from mnv.web import meeting_href, render_meeting, render_not_found, render_unavailable`. Keep `HTTPException`, `FastAPI`, `Counter`, `Path`, `re`, `isfinite`. Ruff F401 flags any leftover [VERIFIED: ruff passed on the prototype].

Import changes in `web.py`: add `from pathlib import Path`, `from fastapi import FastAPI, HTTPException`, `from fastapi.responses import HTMLResponse`, and `from mnv.api import _INDEX_ERRORS, DEFAULT_K, INDEX_UNAVAILABLE, MEETING_NOT_FOUND, _load_meeting, _search_results`. Update the module docstring: it currently says "This module only builds strings; it imports nothing from the mnv package", which stops being true.

No name clash: `web.py` has `_STYLE`, `_page`, `_message_page`, `ANCHOR_PREFIX`, `utterance_anchor`, `meeting_href`, `render_*`; the moved names are `_PAGE_STYLE`, `_render_result`, `_render_page`, `NO_MATCHES`. Keep the two stylesheets and the two page shells separate (do not unify them: the HTML bytes must not change).

### Pattern 1: register function with a function-level import (recommended)

Verified quotes from the files read this session (values the code relies on):
- `api.py:35`: `_INDEX_ERRORS = (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError)`
- `api.py:21-23, 26`: `MEETING_NOT_FOUND = "meeting not found"` / `INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"` / `DEFAULT_K = 5`
- `check_pr_media.py:15-23`: `UI_PATH_GLOBS = (` ... `"src/mnv/web.py",` `"src/mnv/web/**",` ... `)`

```python
# src/mnv/web.py (new top and new tail; everything else in the file stays as is)
from html import escape
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from mnv.api import (
    _INDEX_ERRORS,
    DEFAULT_K,
    INDEX_UNAVAILABLE,
    MEETING_NOT_FOUND,
    _load_meeting,
    _search_results,
)

NO_MATCHES = "No matches found."   # moved with its comment

# ... existing _STYLE, _page, utterance_anchor, meeting_href, render_*, _message_page ...
# ... moved _PAGE_STYLE, _render_result, _render_page ...

def register_pages(app: FastAPI, index_dir: Path) -> None:
    """Add the search page and the meeting page to app; the index is loaded on each request."""

    @app.get("/", response_class=HTMLResponse)
    def index_page(q: str | None = None) -> HTMLResponse:
        ...  # body copied unchanged from api.py:263-274

    @app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
    def meeting_page(meeting_id: str) -> HTMLResponse:
        ...  # body copied unchanged from api.py:281-289
```

```python
# src/mnv/api.py, end of create_app (after the two /api routes)
    # Lazy: mnv.web imports this module for the lookups, so a top-level import would be a cycle.
    from mnv.web import register_pages

    register_pages(app, index_dir)
    return app
```

Why this order works: importing `mnv.api` loads no `mnv.web` code. Importing `mnv.web` first loads `mnv.api` completely, then defines its own names. `create_app` runs after both modules are loaded. [VERIFIED: ran `import mnv.web` and `import mnv.api` first, each in a fresh `python -I` interpreter, against the prototype: both ok.]

Why the alternative does not work [VERIFIED: ran it on the router variant of the prototype, with `from mnv.web import create_page_router` at the top of `api.py`; the function name differs but the cycle is the same]: the two imports gave `ImportError: cannot import name 'create_page_router' from partially initialized module 'mnv.web' (most likely due to a circular import)` and `ImportError: cannot import name '_INDEX_ERRORS' from partially initialized module 'mnv.api'`.

Private names (`_search_results`, `_load_meeting`, `_INDEX_ERRORS`) are imported across modules. Ruff's rule set here is the default (`pyproject.toml` has only `line-length = 100`), so it does not flag this. Do not rename them; renaming is extra scope.

### Anti-Patterns to Avoid
- **Top-level import in both directions:** fails at import (shown above).
- **Moving lookups or constants "while here":** the ticket says JSON routes and the tests' import surface stay in `api.py`. Moving them is the fallback option only.
- **Unifying `_STYLE` and `_PAGE_STYLE` or the two page shells:** changes bytes.
- **Re-exporting page names from `api.py` (for example `from mnv.web import ...` to keep old names alive):** brings back the top-level import and defeats the "no HTML in api.py" criterion. No test imports page names from `mnv.api` (see below).
- **Registering page routes in a different place from `create_app`:** tests build the app with `create_app` from `mnv.api`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Before/after proof of identical output | A committed golden-file HTML snapshot suite | A one-off capture script run before and after the edit (see Validation Architecture) | The four existing test files already pin the HTML structure and fixed messages; a golden file would duplicate them and force a snapshot update on every later UI change |
| Layout proof | `grep` over source text for route decorators | Ask the running app which file defines each route and feed that path to the real `ui_paths` | Checks the contract (UI code sits where the media check looks), not how the file reads |
| Import-cycle guard | A comment only | A subprocess import test (`python -I -c "import mnv.web"`) | Cycle bugs depend on which module is imported first; only a fresh interpreter shows that |

**Key insight:** this is a cut-and-paste refactor. Every extra transformation (renaming, re-indenting, new helper layers) is a chance to change bytes or scope. The less the route bodies change, the stronger the "no behaviour change" claim.

## Runtime State Inventory

This is a code move (a refactor), so each category is answered explicitly.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None. The saved index (`index.json` in the index folder, FORMAT_VERSION 2) holds meeting data, not module or function names. Verified by reading `api.py`: it stores no module path. | none |
| Live service config | None. No external service is configured with these module names; the app is local and has no network calls (CLAUDE.md). | none |
| OS-registered state | None. No launchd, systemd, Task Scheduler or pm2 entry; the repo has only `.github/workflows/ci.yml` and `pr-media.yml`. | none |
| Secrets and env vars | None. No keys (CLAUDE.md: no API keys). `GITHUB_EVENT_PATH` is read only by `check_pr_media.py`, which does not change. | none |
| Build artifacts / installed packages | The project is an editable install (`.venv/lib/*/site-packages/_editable_impl_mini_mnv.pth`), so edited `src/mnv/*.py` is picked up with no reinstall. The console script `mnv = "mnv.cli:main"` in `pyproject.toml` does not import `mnv.api` or `mnv.web`. No `.egg-info` or built wheel is tracked. | none |

Code references to `mnv.api`, `mnv.web`, `api.py` and `web.py` outside `src/` (a repo-wide grep, excluding `.git`, `.harness` and `.planning/phases`): the four test files above, `tests/test_pr_media_check.py` (it lists `src/mnv/web.py` as a UI path), `.github/scripts/check_pr_media.py` (`UI_PATH_GLOBS`), and `.planning/STATE.md` and `ROADMAP.md` (history text). Nothing else. No data migration; code edit only.

## Common Pitfalls

### Pitfall 1: Circular import that only fails in one import order
**What goes wrong:** works under pytest (which imports `mnv.api` first) but `python -c "import mnv.web"` or a future `from mnv.web import ...` fails.
**Why it happens:** `api.py` and `web.py` import each other at top level.
**How to avoid:** the function-level import in `create_app`; the subprocess test imports each module first.
**Warning signs:** `ImportError ... partially initialized module`.

### Pitfall 2: APIRouter hides the routes from `app.routes` in this FastAPI version
**What goes wrong:** a layout test that walks `app.routes` finds only `/api/...` routes and `/openapi.json`, `/docs`, `/redoc`, plus one `_IncludedRouter`. The page paths `/` and `/meetings/{meeting_id}` are missing.
**Why it happens:** FastAPI 0.165.2 keeps included routers lazy. [VERIFIED: printed `app.routes` for the router variant: `_IncludedRouter None None None` after the two `APIRoute` rows. For the base commit and for `register_pages`, all four routes are plain `APIRoute` rows.]
**How to avoid:** use `register_pages(app, index_dir)` (decorators on `app`), so `app.routes` stays flat and the test needs no private API.
**Warning signs:** `KeyError: '/'` in a route-map test.

### Pitfall 3: `/openapi.json` path order changes
**What goes wrong:** a snapshot that includes `/openapi.json` shows a diff. Base order is `/api/search`, `/`, `/api/meetings/{id}`, `/meetings/{id}`. After the move the page routes are registered last: `/api/search`, `/api/meetings/{id}`, `/`, `/meetings/{id}`. `operationId`s, parameters and responses are identical. [VERIFIED: diff of the captured `/openapi.json` bodies, prototype vs base.]
**Why it happens:** registration order follows the code order.
**How to avoid:** leave `/openapi.json` out of the byte comparison and say so in the SUMMARY. It is FastAPI-generated metadata, not a page, a JSON API response or a URL. The paths do not overlap, so request routing is unaffected by order.
**Warning signs:** a reviewer asks about the diff; the SUMMARY already explains it.

### Pitfall 4: `ruff format` style vs. `ruff check`
**What goes wrong:** CI runs only `uv run ruff check .` (`.github/workflows/ci.yml`: `run: uv run ruff check .`), but the repo's existing files are `ruff format` clean (8 of 8 formatted before the change). The prototype had one file that `ruff format --check` would change: a blank line is wanted between the `register_pages` docstring and the first decorator.
**How to avoid:** put a blank line after the docstring; optionally run `uv run ruff format --check src` (a check only; do not reformat other files).

### Pitfall 5: Stale plan truths from phase 17
**What goes wrong:** the executor or verifier reuses a phase 17 truth such as "`src/mnv/api.py` contains `_load_meeting(index_dir, meeting_id)` exactly twice" or "`src/mnv/api.py` registers exactly one route that starts with `/meetings/`". After the move both are false by design.
**How to avoid:** the phase 18 plan states the new truths (page routes in `web.py`, one `_load_meeting` call in each of `api.py` and `web.py`) and does not copy phase 17 gates. Those phase 17 truths were plan-time checks, not tests: no test in `tests/test_api.py`, `tests/test_api_meeting.py`, `tests/test_web.py` or `tests/test_web_meeting.py` reads source files (a grep for `inspect`, `getsource`, `src/mnv` returned nothing).

### Pitfall 6: Hidden edits to `tests/`
**What goes wrong:** "tests unchanged" is checked with `git diff --quiet 2b024a6 -- tests/`. Once the new `tests/test_page_layout.py` is committed, that command exits 1 (a new file is a diff), although no existing test changed.
**How to avoid:** check unchanged existing tests with an added-file-excluding filter (command in Validation Architecture) and check the new file separately.

## Code Examples

### Byte-identical snapshot (one-off; keep outside the repo, for example in `$TMPDIR` or the phase directory)
```python
# snapshot.py OUTDIR DATADIR  -- run once BEFORE the edit and once AFTER, then `diff -r`
import sys, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from mnv.api import create_app
from mnv.index import index_folder

out, data = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
URLS = [
    "/", "/?q=", "/?q=%20%20", "/?q=status%20page", "/?q=zzzzqq",
    "/?q=%3Cscript%3Ealert(1)%3C/script%3E", "/?q=status&q=page",
    "/meetings/2026-11-10-product-review", "/meetings/2026-11-17-incident-retro",
    "/meetings/no-such-meeting", "/meetings/a%2Fb", "/meetings/%E2%82%AC",
    "/api/search?q=status%20page", "/api/search", "/api/search?q=status&k=0",
    "/api/search?q=status&k=3", "/api/meetings/2026-11-10-product-review",
    "/api/meetings/nope", "/nope",
]  # no /openapi.json: see Pitfall 3
with tempfile.TemporaryDirectory() as tmp:
    index_folder(data, Path(tmp) / "index")
    clients = {"ok": TestClient(create_app(Path(tmp) / "index")),
               "missing": TestClient(create_app(Path(tmp) / "no-index"))}
    for name, client in clients.items():
        for i, url in enumerate(URLS):
            r = client.get(url)
            (out / f"{name}-{i:02d}.body").write_bytes(r.content)
            (out / f"{name}-{i:02d}.meta").write_text(
                f"{url}\n{r.status_code}\n{r.headers.get('content-type')}\n"
                f"{r.headers.get('content-length')}\n")
print("captured", len(list(out.glob("*.meta"))), "responses")
```
Run it with the project interpreter, for example `uv run python snapshot.py /tmp/golden data`. Then `diff -r /tmp/golden /tmp/after` must print nothing. A prototype of this script (with `/openapi.json` included) ran against base and prototype: only the two `/openapi.json` files differed [VERIFIED: `diff -rq golden after2`].

### Layout test (new file `tests/test_page_layout.py`; ran against the prototype and against base)
The owner contract is the one the ticket exists for: the code of a page route sits in a file that the PRC-001 media check (`ui_paths`) treats as UI, and the code of a JSON route does not. The test asks the real running app and the real media-check script; it does not grep source text and does not name `mnv.web` (so renaming the module inside `UI_PATH_GLOBS` keeps it valid). The second block guards the import-order failure.
```python
"""Layout proof for ticket 28: the code of the HTML pages lives where the PRC-001 media check
looks for UI changes, and the JSON routes do not.

The requirement text lives in openspec/changes/add-web-ui/specs/contributing/spec.md.
"""

import importlib.util
import inspect
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

from mnv.api import create_app

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "check_pr_media", ROOT / ".github" / "scripts" / "check_pr_media.py"
)
media = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(media)

PAGES = ["/", "/meetings/{meeting_id}"]
JSON = ["/api/search", "/api/meetings/{meeting_id}"]


def route_file(tmp_path, path: str) -> str:
    """The repo-relative file that defines the route's function."""
    app = create_app(tmp_path / "index")  # never reads the disk here
    route = next(r for r in app.routes if isinstance(r, APIRoute) and r.path == path)
    return Path(inspect.getsourcefile(route.endpoint)).relative_to(ROOT).as_posix()


@pytest.mark.parametrize("path", PAGES)
def test_page_route_is_defined_in_a_ui_path(tmp_path, path):
    file = route_file(tmp_path, path)
    assert media.ui_paths([file]) == [file]


@pytest.mark.parametrize("path", JSON)
def test_json_route_is_not_defined_in_a_ui_path(tmp_path, path):
    assert media.ui_paths([route_file(tmp_path, path)]) == []


@pytest.mark.parametrize("module", ["mnv.api", "mnv.web"])
def test_module_imports_first_in_a_fresh_interpreter(module):
    done = subprocess.run(
        [sys.executable, "-I", "-c", f"import {module}"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
```
[VERIFIED: copied into a scratch tree next to the prototype: 6 passed, `ruff check` and `ruff format --check` clean with the project's `pyproject.toml`. Same file against the base `src`: 2 failed (`test_page_route_is_defined_in_a_ui_path[/]` and `[/meetings/{meeting_id}]`: the base page routes are defined in `src/mnv/api.py`, which is not a UI path), 4 passed.] So the test proves the move and not only the end state.

Notes:
- Do not add a separate "one app" test: the four existing test files already request both page and JSON routes through the single `create_app(...)` app, and the first test above reads the pages and JSON routes from that one app.
- Do not assert exact route sets (`==`): that would break when a later ticket adds a route, and it checks no ticket 28 contract.
- `inspect.getsourcefile(...).relative_to(ROOT)` needs the editable install that `uv sync` and `uv sync --locked` create (CI runs `uv sync --locked` then `uv run pytest`, `.github/workflows/ci.yml`). `-I` in the subprocess test ignores `PYTHONPATH` and still finds the editable install [VERIFIED: from the worktree, `.venv/bin/python -I -c "import mnv.web, mnv.api"` printed `ok`, and each module imported first on its own printed `web-first-ok` and `api-first-ok`; the install is `.venv/lib/*/site-packages/_editable_impl_mini_mnv.pth`].
- Test-audit check (skill `test-audit`): the test protects an independent architecture contract (where UI code lives, tied to PRC-001), fails before the change for that reason, and survives identifier-only refactors (function and module renames that stay in a UI path). It has no production seam and no mocks. The import-order test guards a real regression class (cycle) that no other test can see, because pytest imports `mnv.api` first.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Page routes and page HTML inside `api.py` | Page routes and HTML in `web.py`; `api.py` keeps JSON | This phase | The media check (`UI_PATH_GLOBS` has `src/mnv/web.py`) sees page changes |
| Routes added with `include_router` appear in `app.routes` | In the installed FastAPI 0.165.2 they sit behind one `_IncludedRouter` wrapper [VERIFIED: printed `app.routes`]. Whether older versions flattened them was not checked [ASSUMED] | Observed in the installed version | Do not rely on `app.routes` for routes added through `include_router` |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A reviewer accepts one function-level import in `create_app` (commented) as the cycle breaker | Pattern 1 | Low. Fallback is the third-module layout in Alternatives Considered; the planner can ask before executing |
| A2 | Not committing a golden HTML snapshot test is acceptable under "every change comes with tests" | Don't Hand-Roll | Low. The new layout test is the change's test, and the 395 existing tests still pin the HTML. If the owner wants a golden test, add it, but note it will pin the exact bytes forever |
| A3 | `/openapi.json` path order is not covered by "responses byte-identical" | Pitfall 3 | Low. Nothing in the specs mentions it; no test reads it. Preserving it would need two separate registrations and is not worth it |
| A4 | Older FastAPI versions flattened `include_router` routes into `app.routes` | State of the Art | None for this phase; the installed 0.165.2 behaviour was observed |
| A5 | A path-to-file layout test (via `ui_paths`) is accepted as the proof of "page routes live in web.py" under the test-audit rules | Code Examples | Low. If the owner wants an explicit module check, add `endpoint.__module__ == "mnv.web"`; it is more coupled to names |

## Open Questions

1. **Owner confirmation needed: `/openapi.json` path order.**
   - What we know: the ticket says responses stay byte-identical. After the move the generated `/openapi.json` lists the two page paths after the two API paths (content otherwise identical). No test or spec covers it.
   - What is unclear: whether the owner counts it as a response that must not change.
   - Recommendation: treat it as out of the comparison, state it in the SUMMARY and the PR body, and let the owner object. Keeping the old order would need two separate registrations.
2. **Does the PR screenshot show anything changed?**
   - What we know: pages are byte-identical, so the screenshot shows the same page. PRC-001 only asks for media on a UI PR; this PR counts as one because it touches `src/mnv/web.py`.
   - Recommendation: the ui-check step captures the search page with results and the meeting page (the same shots as the phase 15 and 17 `ui-check` folders) and states "no visual change".

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | `uv run pytest`, `uv run ruff check .` | yes | on PATH (ran in this session) | none needed |
| Python / project venv | tests | yes | `.venv` in the worktree; project needs >=3.11 | none needed |
| fastapi, starlette | app | yes | 0.165.2, 1.10.0 | none needed |
| git | base-diff checks | yes | base commit `2b024a6` is HEAD | none needed |

No missing dependencies. No network use is needed.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 with `fastapi.testclient.TestClient` (httpx2 in the dev group) |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| Quick run command | `uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_web.py tests/test_web_meeting.py tests/test_page_layout.py -q` |
| Full suite command | `uv run pytest` (baseline at base commit: 395 passed) and `uv run ruff check .` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| WEB-001 | Search page unchanged after the move | existing integration | `uv run pytest tests/test_web.py -q` | yes |
| WEB-002 | Meeting page and its 404 and 503 pages unchanged | existing integration | `uv run pytest tests/test_web_meeting.py -q` | yes |
| WEB-003 | Result link and anchor unchanged | existing integration | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` | yes |
| API-001, API-002 | JSON routes still in `api.py`, unchanged | existing integration | `uv run pytest tests/test_api.py tests/test_api_meeting.py -q` | yes |
| PRC-001 | A page change now edits `src/mnv/web.py`, which the media check lists | existing unit (`ui_paths`) | `uv run pytest tests/test_pr_media_check.py -q` | yes (it already asserts `src/mnv/web.py` is a UI path) |
| Ticket 28 layout | Page route code is in a UI path (`src/mnv/web.py`), JSON route code is not; each module imports first without error | new unit (6 cases) | `uv run pytest tests/test_page_layout.py -q` | no, Wave 0 (written first; must fail on base, pass after the move) |
| Ticket 28 byte-identical | Same status, content type and body for the request set | one-off script (not a test) | `snapshot.py` before and after, then `diff -r` | script in this document |

### Proving the existing tests are unchanged
Base commit is `2b024a6` (equals HEAD at research time).
```bash
# No existing test file modified, deleted, renamed or type-changed (new files are allowed):
test -z "$(git diff --name-only --diff-filter=MDRTUXB 2b024a6 -- tests/)" && echo existing-tests-unchanged
# Before the new test file is committed, the plain form also holds:
git diff --quiet 2b024a6 -- tests/ && echo tests-dir-unchanged
# The only added test file is the layout test:
git diff --name-only --diff-filter=A 2b024a6 -- tests/      # expect: tests/test_page_layout.py
# Product files touched (expect exactly src/mnv/api.py and src/mnv/web.py):
git diff --name-only 2b024a6 -- src/ pyproject.toml uv.lock openspec/ .github/
```
[VERIFIED: the `--diff-filter=MDRTUXB` form returned empty and the plain `git diff --quiet` form exited 0 on the clean tree.] Note the plain `git diff --quiet` form works on the working tree only while the new file is untracked; after it is committed, use the filtered form (Pitfall 6).

### Sampling Rate
- **Per task commit:** the quick run command plus `uv run ruff check .`
- **Per wave merge:** `uv run pytest` and `uv run ruff check .`
- **Phase gate:** full suite green (395 existing + the new layout tests, 0 failed, 0 errors), ruff clean, the snapshot diff empty, the test-unchanged check above, and `uv sync --locked` exits 0 (no dependency change).

### Wave 0 Gaps
- [ ] `tests/test_page_layout.py` - covers the ticket 28 layout criteria (write it first; confirm the two page-route cases fail on base, then pass after the move)
- [ ] Capture `golden` with `snapshot.py` on the unmodified tree before the first source edit

Acceptance criteria to checks (all must be run, not assumed):
1. "No HTML page route or HTML rendering remains in `api.py`": `grep -nE "HTMLResponse|from html import|escape\(|text/html|<html|<!doctype" src/mnv/api.py` prints nothing. (Do not grep the bare word `escape`: the comment `# JSON escapes can decode to lone surrogates ...` at api.py:32 contains it.) [VERIFIED on the prototype: no match with this pattern.]
2. "Page routes are defined in `web.py`" and "JSON routes remain in `api.py`": `tests/test_page_layout.py`. "One app serves both": the existing four test files (they request page and JSON routes through one `create_app` app) and the layout test (it reads all four routes from one app).
3. "Existing tests pass unchanged": full suite plus the unchanged-tests commands above.
4. "PR touches `src/mnv/web.py`": `git diff --name-only 2b024a6 | grep -x src/mnv/web.py`, and `ui_paths(["src/mnv/web.py"])` returns it (checked: `check_pr_media.ui_paths(['src/mnv/web.py','src/mnv/api.py','tests/test_page_layout.py'])` returned `['src/mnv/web.py']`; `api.py` and the new test are not UI paths).
5. "Byte-identical": empty `diff -r` of the before and after snapshots.

## Security Domain

`security_enforcement` is enabled in `.planning/config.json` (ASVS level 1, block on high). The change is a move with no new input, output or dependency, so the security work is to keep the existing controls intact.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No login in this app (proposal non-goal) |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | No users or roles |
| V5 Input Validation / Output Encoding | yes | `html.escape` on every interpolated value (`q` echo with `quote=True`, title, speaker, time, snippet, link href); `parse_k`; keep unchanged |
| V6 Cryptography | no | None |
| V7 Error Handling | yes | Fixed messages only; never exception text or the requested id; keep the `except _INDEX_ERRORS` and `except HTTPException` blocks as they are |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Reflected XSS through `q` on the search page | Tampering | `escape(q, quote=True)` in `_render_page`; existing `tests/test_web.py` covers it; byte-identical snapshot includes a `<script>` query |
| Stored XSS through transcript text, title, speaker | Tampering | `escape(...)` in `render_meeting` and `_render_result`; covered by `tests/test_web_meeting.py` |
| Exception text, path or id leaking in an error page | Information disclosure | Fixed `INDEX_UNAVAILABLE` and `MEETING_NOT_FOUND` pages; snapshot includes the missing-index app and unknown ids |
| Accidentally dropping an `escape` call during the move | Tampering | Copy bodies verbatim; the snapshot and the existing escaping tests catch a change |

## Sources

### Primary (HIGH confidence)
- `src/mnv/api.py`, `src/mnv/web.py` (read this session): the code that moves.
- `.github/scripts/check_pr_media.py` lines 13-23 (read this session): `UI_PATH_GLOBS`.
- `tests/test_api.py`, `tests/test_api_meeting.py`, `tests/test_web.py`, `tests/test_web_meeting.py`: import lines only (`from mnv.api import BAD_K, BAD_QUERY, INDEX_UNAVAILABLE, create_app`; `from mnv.api import INDEX_UNAVAILABLE, create_app`; `from mnv.api import INDEX_UNAVAILABLE, MEETING_NOT_FOUND, create_app`); no test imports from `mnv.web` or reads source text (grep).
- `openspec/changes/add-web-ui/specs/web/spec.md` (WEB-001..003) and `specs/contributing/spec.md` (PRC-001).
- `.planning/phases/17-*/17-CONTEXT.md` and `17-01-PLAN.md`: prior patterns (shared `_load_meeting`; phase 17 truths that become stale).
- Running experiments in the scratchpad (prototype, import-cycle test, route listing, snapshot diff, `uv run pytest` = 395 passed).

### Secondary (MEDIUM confidence)
- None.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - no change; versions read from the running environment.
- Architecture: HIGH - the recommended layout was built and run against the full suite and a request snapshot.
- Pitfalls: HIGH - the cycle, the `_IncludedRouter` behaviour and the `/openapi.json` order were each reproduced.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (stable; the `_IncludedRouter` observation depends on the pinned FastAPI version 0.165.2)
