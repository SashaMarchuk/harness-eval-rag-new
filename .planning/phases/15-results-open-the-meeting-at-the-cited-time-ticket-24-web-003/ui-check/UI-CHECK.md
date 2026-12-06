# Phase 15 UI check (ticket 24, WEB-003)

Date: 2026-12-06. Branch: harness/20261206-021755-f575db/t24.

## How the app was run

- Data: the three files in `data/` plus a generated long meeting `2026-11-20-long-standup.txt`. It has 120 lines, one every 20 seconds, and only line 90 (00:30:00) says `zeppelin`. All of it lives in a scratch folder and is not committed.
- Index: `mnv index data` in the scratch folder gave 4 meetings and 20 chunks.
- Server: `uv run --offline --with uvicorn uvicorn --factory --port 8766 mnv.api:create_app`, live on 127.0.0.1:8766. It was stopped by its exact PID afterwards.
- Browser: Playwright (Chromium). I typed the queries as URLs, clicked the result links like a user, and read `:target` and its position with `getBoundingClientRect`.

## What was seen

| Check | Steps | Result | Screenshot |
|---|---|---|---|
| Long meeting, result near the end | `/?q=zeppelin`, click "Long standup — 2026-11-20" | Opens `/meetings/2026-11-20-long-standup#t-1760`. The page scrolls (scrollY 2451 of 3310). The target line 00:29:20 sits at top 16 px of a 700 px viewport. It has a yellow background (#fff3b0) and a 2 px outline. The `zeppelin` line (00:30:00) is two lines below it, also in view. | `live-02-long-meeting-after-click.png` |
| Search results with links | `/?q=billing` | Two results from the weekly sync. Each title is a link: `#t-5` and `#t-181`. | `live-03-search-billing.png` |
| Same meeting, second result | click the `#t-181` result | Line 00:03:01 "Do we have a test for that now?" is highlighted and in view (top 383 px). Exactly one `:target`. | `live-04-weekly-sync-t-181.png` |
| Same meeting, first result | Back, then click the `#t-5` result | Line 00:00:05 is highlighted and in view (top 91 px). Line `t-181` has no highlight. Each result lands on its own line. | `live-05-weekly-sync-t-5.png` |
| Mobile 375 px | open `#t-1760` at 375×700 | Target in view (top 16 px), box 16–359 px wide, outline not clipped, no horizontal scroll. | `live-06-long-meeting-mobile-375.png` |

Browser console: only a 404 for `/favicon.ico`, as in phase 17. No page errors.

## Notes (not failures)

- The highlighted line is the result's cited utterance: the first line of the matched chunk. Its time equals the time shown in the result (00:29:20). It may not be the line that holds the search word. Here the word is two lines lower and still in view. This matches WEB-003 ("at the cited utterance") and the classify notes.
- The known limitation stays as the owner accepted it in ticket comment 13: two lines that start in the same whole second share one anchor.
- Visual audit: `../15-UI-REVIEW.md` scores 17/24 with no blockers. Its point about clipping on mobile is settled by the 375 px check above. Its other suggestions (more scroll margin, link text, a back link) are design ideas outside the ticket scope.
