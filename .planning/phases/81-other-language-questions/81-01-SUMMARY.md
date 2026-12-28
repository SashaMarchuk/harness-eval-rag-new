---
phase: 81-other-language-questions
plan: "01"
requirements-completed: [BEN-007]
completed: 2026-12-28
---

# Other-language benchmark

Commit 38bb12b added the separate retrieval file, three Ukrainian meetings, the count test and offline instructions.

The first Ukrainian question returned its garden meeting at rank one. The full run covered 15 questions per language. Of the 60 rows, 20 cited English meetings and 40 cited other languages. I checked all 60 parsed passages against their questions. The Ukrainian sources were uk-garden, uk-theatre and uk-workshop.

The hash index returned all 60 report IDs in file order with zero exclusions. Recall at five was 0.3333. Mean reciprocal rank at ten was 0.2354. No translation provider was involved.

I checked the original inputs against the plan baseline. The benchmark and its floors still use the 240 original retrieval rows. Ranking tuning still uses the 20 older rows.

The count test, all 21 benchmark tests and all 36 combined configuration and benchmark tests passed. Ruff passed. OpenSpec validated 26 items.
The full offline suite passed with 3,746 tests, one expected failure and five deselected tests.
