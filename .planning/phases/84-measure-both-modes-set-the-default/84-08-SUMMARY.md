---
phase: 84-measure-both-modes-set-the-default
plan: "08"
status: complete
completed: 2026-12-29
requirements-completed: [TRN-006]
---

# Offline regression checks

Recorded 121 replies from the cached translator. Ran the hash replay and tested both floor boundaries. The English-question lower bounds were +0.070833 with model2vec and +0.050000 with hash. The overall follow-up threshold did not trigger. Both runs lost 0.105263 on the time tag.

The offline suite passed 4,135 tests with one expected failure and five model tests deselected. The benchmark suite passed 97 tests. Ruff and all 26 strict OpenSpec checks passed.
