# Phase 87 browser check

The [original review](87-UI-REVIEW.md) flagged a broken link. The [retest](87-UI-RECHECK.md) confirmed the fix. I repeated the check after the HTTP guard changed.

The lead directed “Decode a URL once, then check.”

- [Search](87-final-search.png) shows the title, speaker, time and snippet for “zebra”.
- [Literal percent escape](87-final-zebra.png) opens from the result at `/meetings/demo%252e#t-1`. The title reads `demo%2e`.
- [Ordinary meeting](87-final-tiger.png) opens from the “tiger” result. Both meetings highlight the cited line.
- [Not found](87-final-404.png) appears with HTTP 404 for `/meetings/%252e%252e`.

Headless Chromium ran at 900 × 600 with synthetic transcripts. The six review scores total 22/24. Visuals, typography, spacing and experience design scored 4 each. Copywriting and color scored 3 each. The error page lacks a return link. Timestamps use two shades of gray.
