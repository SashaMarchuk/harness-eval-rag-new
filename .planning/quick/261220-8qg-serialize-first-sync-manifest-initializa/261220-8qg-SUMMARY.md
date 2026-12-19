---
status: complete
---
# Ticket 124

Commit `33f12fc` retries SQLite's busy response during the initial WAL transition. The retry uses the existing 30-second manifest timeout.

The offline CLI regression reproduced the original lock error. With the fix, both processes completed in eight fresh directories. Each database passed its integrity check and contained the expected 20 source/file keys with matching cache contents.

The focused regression and Ruff passed. The offline suite passed all 2,130 selected tests. Its default marker expression deselected five real-model tests.
