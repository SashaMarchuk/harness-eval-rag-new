---
phase: 80-translator-choice
reviewed: 2026-12-28T02:19:55Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - README.md
  - bench/results/translation/big.json
  - bench/results/translation/ine.json
  - bench/results/translation/mul.json
  - bench/translation.py
  - bench/translation_data.py
  - bench/translation_inputs.json
  - docs/audit/translation.md
  - src/mnv/local_translation.py
  - tests/eval/translation/cases.json
  - tests/test_translation_bench.py
  - tests/test_translation_choice.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 80 — Translator choice

The recorded scores, token counts, pin and published table agree under D3 (model selection).

## Resolved findings

- WR-01 (worker output path) now passes an absolute staging path to the worker. The regression test changes the caller's directory.
- WR-02 (model provenance) now checks the full pinned URL for every file. The regression test changes the model identity while keeping its URLs.

Both fixes are in commit `64fcf68`. The offline suite passed 3,774 tests with one expected failure and five deselected model tests. Ruff and all 26 OpenSpec checks passed.
