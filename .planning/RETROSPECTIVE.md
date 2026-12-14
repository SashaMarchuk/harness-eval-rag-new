# Project Retrospective

## Milestone v7.0 — Collections, turn windows and hybrid search

Shipped 2026-12-15 across five phases and 29 plans.

### What worked

- The fixed fixtures (`tests/fixtures/topics.txt` and the synthetic Ukrainian meeting) and the milestone 5 eval on the format 2 store (hash 0.80 / 1.00 / 0.75, model2vec 0.95 / 1.00 / 0.80) showed that the new store kept retrieval quality.
- Real-process tests of the `mnv build` swap and lock were mutation-checked (plan 39-08).

### What took longer

- Two review findings on PR #103 needed the inserted phase 39.1 (ticket #104) with three gap-closure plans, and one Google Doc case was split off as #105.
- STO-002 covers the write path and the read path, so it was built across phase 38, phase 40 and quick task 261215-3w1 (PR #110). The MCP query paths still lack the prefix check.

### Lesson

When a requirement covers both writing and reading a store, list every read path (CLI and MCP) in the phase that owns it.

## Milestone v6.0 — Providers and readers

Shipped 2026-12-14 across six phases and 37 plans.

### What worked

- Fake servers and fake commands started by the tests kept every provider test offline, so CI never called a network model.
- Synthetic fixtures with expected values next to them made each reader easy to check, including an unpunctuated Ukrainian transcript.

### What took longer

- The readers (phase 35) and the sources (phase 36) were built as separate tickets, so `mnv sync` and `mnv add` did not use the readers until an extra phase 37 (ticket #93).
- Verification found a concurrency gap in the first manifest write that no test covered. It is deferred as tech debt.

### Lesson

When one task group produces a part that another group consumes, plan the wiring in the consuming phase. Add a concurrency test whenever a phase introduces a shared file or database.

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
