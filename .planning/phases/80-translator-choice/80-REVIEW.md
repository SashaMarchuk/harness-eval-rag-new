---
phase: 80-translator-choice
reviewed: 2026-12-28T02:11:35Z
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
  warning: 2
  info: 0
  total: 2
  necessity: 2
status: issues_found
---

# Phase 80 — Translator choice

The recorded scores, token counts, pin and published table agree under D3 (model selection).

## WR-01 — Worker output path

In `bench/translation.py`, the worker changes its working directory to the repository root. A relative staging path from a caller in another directory can point elsewhere. Pass an absolute staging path.

## WR-02 — Model provenance

In `bench/translation_data.py`, the URL checks accept another repository with the same revision string. A matching checksum still leaves the recorded model identity unchecked. Bind each file URL to its declared repository.
