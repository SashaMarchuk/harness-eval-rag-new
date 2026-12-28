# Phase 87 browser retest

The search link that failed in the [earlier audit](87-UI-REVIEW.md) now opens the cited line. I used standalone headless Chromium at 900 × 600 with two synthetic transcripts.

- [Search](87-recheck-search.png) shows the title, speaker, time and snippet for “zebra”.
- [Meeting with a literal percent escape](87-recheck-zebra.png) opens from the search result at `/meetings/demo%252e#t-1`. The title reads `demo%2e` and the cited line has a yellow highlight.
- [Ordinary meeting](87-recheck-tiger.png) opens from the “tiger” result with the same highlight.
- [Not found](87-recheck-404.png) appears with HTTP 404 for `/meetings/%252e%252e`. The page gives no link back to search.

The retest resolves the experience design blocker in the earlier audit. The lead's decision was “Decode a URL once, then check.”
