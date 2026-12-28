---
phase: 80-translator-choice
reviewed: 2026-12-28T03:00:18Z
depth: standard
files_reviewed: 13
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
  - tests/test_config_docs.py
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

## Summary

The recorded scores, token counts, pin and published table agree under D3 (model selection). The planned configuration row matches the winning result.

## Resolved findings

- WR-01 (worker output path) now passes an absolute staging path to the worker. The regression test changes the caller's directory.
- WR-02 (model provenance) now checks the full pinned URL for every file. The regression test changes the model identity while keeping its URLs.
- WR-03 (partial publication) now rejects directories and symbolic links before starting workers. Both replay cases verify that the original result survives and no worker starts.
