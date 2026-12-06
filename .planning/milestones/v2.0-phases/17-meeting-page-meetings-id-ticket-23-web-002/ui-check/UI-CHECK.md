# Phase 17 UI check (ticket 23, WEB-002)

Date: 2026-12-06. Branch: harness/20261206-021755-f575db/t23.

## How the page was run

- Index built from `data/` into a scratch folder (`mnv index data`: 3 meetings, 4 chunks).
- App served with `uvicorn` on 127.0.0.1:8765 using `create_app(<scratch index>)`.
- Page opened in the Playwright browser (accessibility snapshot) and captured with Chromium headless shell.

## What was seen

| Screen | URL | Result | Screenshot |
|---|---|---|---|
| Meeting page, desktop 1280px | `/meetings/2026-11-10-product-review` | 200; title "Product review — 2026-11-10"; 9 of 9 utterances in file order, each with hh:mm:ss time, speaker, full text | `meeting-page-desktop.png` |
| Meeting page, mobile 390px | same | Text wraps, no horizontal scroll, all 9 lines visible | `meeting-page-mobile.png` |
| Unknown id | `/meetings/no-such-meeting` | 404 HTML page, heading "Not found", text "meeting not found"; id not echoed | `not-found-404.png` |

Extra checks (curl):
- `/meetings/2026-11-03-weekly-sync`: 200, 13 utterances (file has 13 lines).
- `/meetings/2026-11-17-incident-retro` (VTT, no title): 200, 6 utterances, title falls back to the id.
- `/meetings/%3Cb%3Ex`: 404 HTML page; no markup injected.
- Browser console: only a 404 for `/favicon.ico` (no favicon is served); no page errors.

## Observation (not a failure)

- An id containing an encoded slash (`%2F`) does not match the route, so FastAPI returns its default JSON 404, not the HTML 404 page. Meeting ids never contain a slash, so the WEB-002 scenario is not affected.

Visual audit: see `../17-UI-REVIEW.md` (18/24, no blockers).
