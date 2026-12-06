# Phase 14 UI check (ticket 22, WEB-001)

Server: `mnv.api:create_app` on 127.0.0.1, served through a stdlib HTTP wrapper around FastAPI TestClient (uvicorn is not in the venv). Index built from `data/` with `mnv index data` in a scratch folder (4 chunks). A second server used an empty folder, so it had no index.

| File | URL | HTTP | Seen |
|---|---|---|---|
| 01-empty-page.png | `/` | 200 | Heading, search box, button; no message |
| 02-results-status-page.png | `/?q=status+page` | 200 | 2 results; each shows meeting title, speaker, hh:mm:ss time, snippet |
| 03-no-matches.png | `/?q=zzqx` | 200 | "No matches found." |
| 04-index-missing-503.png | `/?q=status` (no index) | 503 | "the search index is missing or unreadable; build it with: mnv index <folder>" |
| 05-blank-query.png | `/?q=+++` | 200 | Same as plain page; no message |
| 06-the-with-k1.png | `/?q=the&k=1` | 200 | Same results as `/?q=the` (both 1971 bytes); `k` ignored |

Browser: Playwright typed "status page" in the search box and pressed Enter. The form went to `/?q=status+page` and showed the 2 results. The only console error was `/favicon.ico` 404.
Screenshots: chrome-headless-shell 1255, 900x600 (Playwright MCP screenshots timed out).
Meeting 2026-11-17-incident-retro has no title line in its VTT file, so its title falls back to the meeting id (API-001 `result_fields`).
