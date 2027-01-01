# Project Retrospective

## Milestone v15.0 — One store, one way in

Completed 2027-01-02 across eight phases and 16 plans. The closeout had 5,089 default tests.

### What worked

- Each phase tested its scenarios through the command line, with a temporary data folder.
- Generated histories for removal and generated stores for rebuild checked orders of commands that nobody had written down.
- The jobs on hosted Linux, macOS and Windows showed that no command started on Windows.

### What the reviews found and the tests had not

- Text of a removed meeting stayed in temporary files after an interrupted write.
- A removed meeting came back when the import ran from another folder.
- A removal hung on its own lock when the data folder was also a store folder.
- A build beside a torn DuckDB log left a store that nothing could open.

Each of these became a test. Most needed two commands, two folders or a stop at a bad moment.

### What took longer

- Removal needed four further rounds after its four plans. The scope of one removal (which stores, which records, which folder) was settled during the reviews, not before the first plan.
- A real-model test went stale when the default store moved. The default run and CI do not select these tests, so only the closeout audit showed it.

### Still open

- Ticket 281: replacing an open store on Windows. Removal and rebuild have not run on real Windows yet.
- Ticket 282: instructions for an installed tool.
- Ticket 285: `find` is slower since the score fusion of v14.0.
- Ticket 286: `run_query` can return local paths.
- Tickets 289 and 290, the findings of the [audit](milestones/v15.0-MILESTONE-AUDIT.md): `mnv find` shows no extracted items, one real-model test is stale, and three comments name the old OpenSpec path.

### Lesson

Compare each modified requirement with the current spec before the archive, because the spec can gain lines after the change was written. For a command that deletes or replaces data, write the table of stores, records, folders and interruptions before the first plan. Run the real-model tests before each merge that changes a default.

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
