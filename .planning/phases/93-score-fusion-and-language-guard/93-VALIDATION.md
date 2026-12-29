# Phase 93 validation

| Plan | Source | Scenario checks |
| --- | --- | --- |
| 01 | SEM-003 | Convex arithmetic, Language guard, Several stores, Fusion arithmetic |
| 02 | RNK-001 | Reproducible, Both sets count |
| 02 | SEM-003 | Default weight |
| 03 | RNK-002 | Gate, Modes measured again |
| 03 | BEN-002 | Headroom, CI floors |

| Task | Execution evidence |
| --- | --- |
| 01.1 | Loader, CLI, answer and adapter settings tests |
| 01.2 | Ranked list limits, pooled ranges, raw metadata, tie order, detector boundaries and Faros regression |
| 02.1 | D2 fold membership, grid, paired set means and tie tests |
| 02.2 | QLT-003 file checks, two hash runs, byte comparison and loader parity |
| 03.1 | Cached model report, paired intervals by set and tag, strict gate boundary tests and ranking.md |
| 03.2 | Default and override checks, conditional language mode replay, README table tests |
| 03.3 | BEN-001 measurements, BEN-002 floor tests, offline pytest, Ruff and strict OpenSpec validation |

Run each task's tests before proceeding. Check the two hash outputs with cmp and compare the cached model report to ranking.md. Use local fixtures for offline tests. Keep raw data out of Git. Review the final diff against group 1.
