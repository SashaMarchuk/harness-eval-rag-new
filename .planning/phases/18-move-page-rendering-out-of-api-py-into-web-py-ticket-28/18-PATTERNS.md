# Phase 18: Move page rendering into web.py (ticket 28) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 3 (2 modified, 1 new)
**Analogs found:** 3 / 3

All analog paths are git-tracked (checked with `git ls-files`).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/api.py` (modify) | route + service (composition point) | request-response | itself (`create_app`) | exact |
| `src/mnv/web.py` (modify) | route + view (HTML renderers) | request-response | `src/mnv/api.py` (`index_page`, `meeting_page`, `_render_*`) | exact (cut and paste) |
| `tests/test_page_layout.py` (new) | test | file-I/O + subprocess | `tests/test_pr_media_check.py` (loads `check_pr_media.py`), `tests/test_console_script.py` (subprocess) | role-match |

## Pattern Assignments

### `src/mnv/web.py` (route + view, request-response)

**Analog:** `src/mnv/api.py` (the code moves out of it verbatim; keep bodies and indentation unchanged).

**Move list** (current line numbers in api.py):
- `NO_MATCHES` and its comment (lines 24-25)
- `_PAGE_STYLE`, `_render_result`, `_render_page` (lines 159-206)
- route `index_page` (inside `create_app`, ~lines 262-274)
- route `meeting_page` (inside `create_app`, ~lines 280-289)

Keep `_STYLE`/`_PAGE_STYLE` and `_page`/`_render_page` separate. Merging them changes bytes.

**New imports for web.py** (existing top is `from html import escape` / `from urllib.parse import quote`):
```python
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
```
The module docstring currently ends "This module only builds strings; it imports nothing from the mnv package." Update it, since that stops being true.

**Core pattern** (wrap the two moved routes; decorators and bodies copied unchanged from api.py):
```python
def register_pages(app: FastAPI, index_dir: Path) -> None:
    """Add the search page and the meeting page to app; the index is loaded on each request."""

    @app.get("/", response_class=HTMLResponse)
    def index_page(q: str | None = None) -> HTMLResponse:
        # A blank query shows the plain page and never reads the index.
        if q is None or not q.strip():
            return HTMLResponse(_render_page(""))
        try:
            results = _search_results(index_dir, q, DEFAULT_K)
        except _INDEX_ERRORS:
            # Never show the exception: its text can hold the path or the OS error.
            return HTMLResponse(_render_page(q, message=INDEX_UNAVAILABLE), status_code=503)
        if not results:
            return HTMLResponse(_render_page(q, message=NO_MATCHES))
        return HTMLResponse(_render_page(q, results))

    @app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
    def meeting_page(meeting_id: str) -> HTMLResponse:
        try:
            meeting = _load_meeting(index_dir, meeting_id)
        except HTTPException as exc:
            # Fixed pages only: never the id, exc.detail or any exception text.
            if exc.status_code == 404:
                return HTMLResponse(render_not_found(MEETING_NOT_FOUND), status_code=404)
            return HTMLResponse(render_unavailable(INDEX_UNAVAILABLE), status_code=503)
        return HTMLResponse(render_meeting(meeting))
```
Put a blank line between the `register_pages` docstring and the first decorator (`ruff format` style). `render_*` and `meeting_href` are already in web.py, so no import is needed for them.

---

### `src/mnv/api.py` (composition point, request-response)

**Analog:** itself. `create_app` keeps the two `/api/...` routes and ends by wiring the pages.

**Imports to remove:** `from html import escape`, `from fastapi.responses import HTMLResponse`, `from mnv.web import meeting_href, render_meeting, render_not_found, render_unavailable`, and `NO_MATCHES`. Ruff F401 flags any leftover. Keep `HTTPException`, `FastAPI`, `Counter`, `Path`, `re`, `isfinite`.

Update the module docstring, which still mentions "plus the search page (WEB-001)".

**Cycle breaker** (end of `create_app`, replacing the removed routes):
```python
    # Lazy: mnv.web imports this module for the lookups, so a top-level import would be a cycle.
    from mnv.web import register_pages

    register_pages(app, index_dir)
    return app
```
Stay in api.py unchanged: all constants except `NO_MATCHES`, `_INDEX_ERRORS`, `parse_k`, `result_fields`, the validators, `_index_titles`, `_search_results`, `_format_utterance`, `_load_meeting`, `api_search`, `api_meeting`.

**Acceptance grep** (must print nothing): `grep -nE "HTMLResponse|from html import|escape\(|text/html|<html|<!doctype" src/mnv/api.py`. Do not grep the bare word `escape`; the comment at api.py:32 contains it.

---

### `tests/test_page_layout.py` (test, file-I/O + subprocess)

**Analog 1:** `tests/test_pr_media_check.py` lines 1-22 (load `check_pr_media.py` by path).
```python
SCRIPT = Path(__file__).resolve().parent.parent / ".github" / "scripts" / "check_pr_media.py"
_spec = importlib.util.spec_from_file_location("check_pr_media", SCRIPT)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
```
**Analog 2:** `tests/test_console_script.py` lines 1-40 (subprocess style: `ROOT = Path(__file__).resolve().parent.parent`, `subprocess.run([...], capture_output=True, text=True, check=False)`, and `assert result.returncode == 0, result.stderr`).

**Analog 3:** `tests/test_web.py` lines 1-17 (header: docstring with "The requirement text lives in openspec/..." line; `from mnv.api import ..., create_app`).

**Conventions to copy:** module docstring naming the spec path, `pytest` parametrize, `tmp_path` fixture, `check=False` on `subprocess.run`, no mocks. Use `-I` for the fresh interpreter. The editable install still resolves `mnv`.

**Core pattern:** use the file in RESEARCH.md "Layout test", lines 317-372. In short:
- `route_file(tmp_path, path)` builds `create_app(tmp_path / "index")` (never reads disk), finds the `APIRoute` for `path`, and returns `inspect.getsourcefile(route.endpoint)` relative to ROOT as posix.
- Pages `["/", "/meetings/{meeting_id}"]` must satisfy `media.ui_paths([file]) == [file]`.
- JSON routes `["/api/search", "/api/meetings/{meeting_id}"]` must satisfy `media.ui_paths([file]) == []`.
- Parametrized subprocess `python -I -c "import mnv.api"` and `"import mnv.web"` each exit 0.

Name the loaded script `media` (or reuse `m` as in the analog). Routes must be plain `APIRoute` rows in `app.routes`. This is why `register_pages` is used and not `include_router` (FastAPI 0.165.2 wraps included routers in an opaque `_IncludedRouter`).

Expected: the two page-route cases fail on base commit and pass after the move.

## Shared Patterns

### Fixed-message errors (V7)
**Source:** `src/mnv/api.py` (`index_page`, `meeting_page`, `_load_meeting`)
**Apply to:** every moved route. Never show exception text or the requested id; keep `except _INDEX_ERRORS` and `except HTTPException` as is.

### Escaping (V5)
**Source:** `_render_result`, `_render_page` (`escape(..., quote=True)` for `q` and href)
**Apply to:** the moved renderers. Copy verbatim.

### Test header convention
**Source:** `tests/test_web.py:1-4`: docstring + "The requirement text lives in openspec/..." line. Do not restate requirement text.

### Cross-module import surface
Tests import `create_app`, `INDEX_UNAVAILABLE`, `MEETING_NOT_FOUND`, `BAD_K`, `BAD_QUERY` from `mnv.api`. They must stay importable there. No test imports from `mnv.web`.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| (none) | | | Import-cycle guard by fresh interpreter has no exact analog; `test_console_script.py` is the closest subprocess style |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`, `.github/scripts/`
**Files scanned:** api.py, web.py, test_pr_media_check.py, test_console_script.py, test_web.py (headers), RESEARCH.md
**Pattern extraction date:** 2026-12-06
