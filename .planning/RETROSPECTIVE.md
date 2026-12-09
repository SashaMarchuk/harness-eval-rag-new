# Project Retrospective

## Milestone v5.0 — MCP retrieval

Shipped 2026-12-10 across five implementation phases and nine plans.

### What worked

- The shared integration branch let each ticket validate its changes against the preceding work. Independent checks on the final heads preserved regressions from both sides.
- Hash embeddings supported deterministic offline CI. A separate cached-model run checked real model scores and CLI output.

### What took longer

- Several phase branches had diverged around the query executor and retrieval handlers. Reconciling in dependency order avoided repeating those conflicts.
- The scheduler ended after the tracker issues closed, before recording the final two merges. The supported merge confirmation and lifecycle checks recovered those records.

### Lesson

Verify the final integration tree and installed entry points again once all dependent PRs are on `main`. Preserve the phase reports and record which commit the closeout checks used.
