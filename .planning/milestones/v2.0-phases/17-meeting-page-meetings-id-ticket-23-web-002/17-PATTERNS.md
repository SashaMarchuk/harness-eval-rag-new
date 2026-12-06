# Phase 17: Meeting page /meetings/<id> (WEB-002) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 3 (1 modified, 2 new)
**Analogs found:** 3 / 3

## File Classification

| File | Role | Data Flow | Closest Analog | Match |
|------|------|-----------|----------------|-------|
| `src/mnv/api.py` (modify: extract `_load_meeting`, add HTML route) | route + helper | request-response | itself, `api_meeting` (lines 167-195) | exact |
| `src/mnv/web.py` (new: `render_meeting`, `render_not_found`, `render_unavailable`) | utility (pure renderer) | transform | `_format_utterance` / `format_time` (pure functions) | role-match |
| `tests/test_web_meeting.py` (new) | test | request-response | `tests/test_api_meeting.py` | exact |

## Pattern Assignments

### `src/mnv/api.py` (modify)

**Analog:** the current `api_meeting` body, `src/mnv/api.py` lines 167-195. Move it unchanged into a module-level `_load_meeting(index_dir, meeting_id) -> dict`, placed after `_format_utterance` (line 142-146).

**Imports now** (lines 11-14). Add `from fastapi.responses import HTMLResponse` and `from mnv.web import render_meeting, render_not_found, render_unavailable`:
```python
from fastapi import FastAPI, HTTPException

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION, K1, TOKENIZER, B
from mnv.search import Hit, SearchError, format_time, load_index, search
```

**Core pattern to move** (lines 169-195). Keep the 404 raise outside the `try`:
```python
try:
    index = load_index(index_dir)
    if not isinstance(index, dict) or index.get("version") != FORMAT_VERSION:
        raise SearchError("unsupported index format")
    ...
            return {"meeting_id": meeting_id, "title": title or meeting_id,
                    "utterances": [_format_utterance(utterance) for utterance in utterances]}
except (SearchError, KeyError, TypeError):
    # One fixed message: the SearchError text can hold the path and the OS error.
    raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)
```

**New routes in `create_app`** (RESEARCH Pattern 1). Catch `HTTPException` locally. Add no global handler, because `/api/*` bodies must stay `{"detail": ...}`.
```python
@app.get("/api/meetings/{meeting_id}")
def api_meeting(meeting_id: str) -> dict:
    return _load_meeting(index_dir, meeting_id)

@app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
def page_meeting(meeting_id: str) -> HTMLResponse:
    try:
        meeting = _load_meeting(index_dir, meeting_id)
    except HTTPException as exc:
        if exc.status_code == 404:
            return HTMLResponse(render_not_found(), status_code=404)
        return HTMLResponse(render_unavailable(), status_code=503)
    return HTMLResponse(render_meeting(meeting))
```

### `src/mnv/web.py` (new)

**Analog:** pure helpers in `src/mnv/api.py` (`_format_utterance`, lines 142-146) and `format_time` in `src/mnv/search.py` (lines 95-99). They are small, typed, have a one-line docstring and do no I/O.

**Conventions to copy:** a module docstring that points to the spec path and does not restate it (see `api.py` lines 1-4). Line length is 100.

**Rules (D-08, RESEARCH Pattern 2):**
- Use `html.escape(s, quote=True)` on title, speaker, text and time.
- Use `utterance["time"]` as given; do not call `format_time` again.
- Use `<li data-seconds=".." data-time="..">`, not ids.
- The 404 page has fixed text and does not echo the id.
- The 503 page uses `escape(INDEX_UNAVAILABLE)`. Import the constant from `mnv.api`. This is a circular import: `api` imports `web`, so import `INDEX_UNAVAILABLE` lazily, or have `render_unavailable(message)` take it as an argument (preferred, and no cycle).

### `tests/test_web_meeting.py` (new)

**Analog:** `tests/test_api_meeting.py`

**Header and fixtures** (lines 1-30):
```python
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.index import index_folder
from mnv.ingest import read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def client_for(folder: Path, tmp_path: Path) -> TestClient:
    index_folder(folder, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))
```
Reuse these helpers by copying the pattern. Do not import from another test module. For the cases (untitled file at lines 80-90, transcript order `m.txt` at 93-118, 503 cases at 121-143, title-only at 66-76), copy the setup from that file. Assert HTML (`text/html`, `<html`) instead of JSON. Escape expected strings with `html.escape`. The test list is in RESEARCH "Code Examples".

## Shared Patterns

- **One data source (D-01):** every HTML path goes through `_load_meeting`. `tests/test_api_meeting.py` and `tests/test_api.py` must pass unchanged.
- **Fixed error text:** never forward exception text or paths. See the `from None` pattern at `api.py` lines 192-194.
- **Merge hygiene:** tickets 22 and 24 also edit `api.py`. Keep the `api.py` hunk small and put rendering in `web.py`. If a sibling lane already made `web.py`, add functions to it.

## No Analog Found

| File | Reason |
|------|--------|
| HTML rendering in `web.py` | No HTML exists in the repo. Use RESEARCH Pattern 2 (stdlib `html.escape`, no new dependency). |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/` (all tracked files, checked with `git ls-files`)
**Files scanned:** about 20
**Pattern extraction date:** 2026-12-06
