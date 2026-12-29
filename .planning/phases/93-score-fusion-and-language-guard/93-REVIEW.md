---
phase: 93-score-fusion-and-language-guard
reviewed: 2026-12-29T01:13:14Z
depth: standard
files_reviewed: 20
files_reviewed_list:
  - README.md
  - bench/candidates/embeddings/current.py
  - bench/compare.py
  - bench/results/embeddings/current.json
  - bench/test_compare.py
  - bench/test_tune_fusion.py
  - bench/tune_fusion.py
  - docs/audit/baseline.json
  - docs/audit/fusion-tuning.json
  - docs/audit/ranking.md
  - openspec/changes/ranking-for-every-language/design.md
  - openspec/changes/ranking-for-every-language/specs/benchmark/spec.md
  - src/mnv/answer.py
  - src/mnv/config.py
  - src/mnv/find.py
  - tests/test_cli_find.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_cross_language.py
  - tests/test_find.py
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 93 score fusion and language guard

## Summary

Reviewed the search and answer paths, configuration, tuning, gate and audit records against SEM-003, RNK-001 and RNK-002. The lead specified “In tuning and gate, ingest all 70 QMSum meetings of validation and test into ONE store and search them together.” Both paths use the shared store in `datasets`. The recorded reciprocal rank fusion recall of 0.311157 differs from the design reference by 0.000157. The negative lower bound agrees with the retained default.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01 (WARNING) Model measurements can fetch weights

**File:** `bench/tune_fusion.py:57-69`

**Issue:** The ranking command in `bench/compare.py:111` always selects model2vec. The optional model2vec tuning path uses the same loader. Neither requires offline access. Ingestion passes `local_files_only=replaying` at `src/mnv/store.py:575`. This run uses no replay, so the download call at `src/mnv/embeddings.py:68` can contact the service and fetch missing weights.

**Fix:** Require `HF_HUB_OFFLINE=1` before model evaluation in the shared dataset loader, following `bench/language_modes.py:208`. Test rejection before ingestion and preserve the hash path.

### WR-02 (WARNING) The mode refresh test cannot detect a missing measurement

**File:** `bench/test_compare.py:106-113`

**Issue:** The test passes a list append callback to `refresh_modes`. Only this test calls the helper in `bench/compare.py:101-103`. The test would still pass if the mode runner measured only one mode or never wrote the audit. The current decision retained reciprocal rank fusion, so this does not invalidate the recorded results.

**Fix:** Exercise the real mode runner and publication with a small offline fixture and a temporary audit path. Check both modes in the written JSON on a simulated change and confirm the file stays untouched when the decision is unchanged.
