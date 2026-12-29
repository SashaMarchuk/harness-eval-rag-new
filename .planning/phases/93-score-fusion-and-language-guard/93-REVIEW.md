---
phase: 93-score-fusion-and-language-guard
reviewed: 2026-12-29T06:44:23Z
depth: standard
files_reviewed: 28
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
  - docs/audit/language-modes.json
  - docs/audit/language-modes.md
  - docs/audit/ranking.md
  - openspec/changes/ranking-for-every-language/design.md
  - openspec/changes/ranking-for-every-language/specs/benchmark/spec.md
  - openspec/changes/ranking-for-every-language/specs/semantic-search/spec.md
  - src/mnv/answer.py
  - src/mnv/config.py
  - src/mnv/find.py
  - tests/test_cli_find.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_cross_language.py
  - tests/test_find.py
  - tests/test_http_access.py
  - tests/test_language_modes.py
  - tests/test_mcp_retrieval.py
  - tests/test_mcp_search_payload.py
  - tests/test_question_mcp.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 93 score fusion and language guard

## Summary

Reviewed the current ranking code after integration. The lead stated “the gate result (convex, 0.5) is accepted.” All five recorded folds selected 0.5. The audit, configuration and README agree. Both previous warnings are resolved. The dataset loader checks offline mode before model evaluation. The mode refresh test reads the published report for both modes.

The default access test compares all three users against restricted server configurations. The board collection leads both raw score lists. The test compares ordered hits, answer responses and provider inputs with and without a collection filter. The explicit RRF test list and reasons in 93-REVIEW-FIX.md match the current fixtures.

## Narrative Findings (AI reviewer)

### Integration review

Reviewed the 28 files against the merged main branch. The merge left the ranking implementation unchanged. The answer path passes the configured search settings in both language modes. Citation keys are assigned after retrieval and context selection. The citation correction preserves distinct keys when two collections return the same window ID.

The HTTP handlers restrict the stores before ranking. The default access test checks both request forms against restricted configurations. The reciprocal rank fusion controls listed in 93-REVIEW-FIX.md still match the tests.

The lead stated “the gate result (convex, 0.5) is accepted.” The recorded lower bounds pass all five RNK-002 checks. The held-out BEN-001 score matches the default embedder baseline. The hash baseline recall@5 matches the multilingual hash result of 0.4875. The weekly QMSum runner and its floors are unchanged. No open findings.

### Independent training check

The follow-up review found no open issues. The new RNK-002 test uses three synthetic meetings and a hash embedder. It checks the requested model, one shared index, one search per question and exactly two rankings per search. The test uses 0.7 to distinguish the selected weight from the configured default. Equal recall produces a zero lower bound, so the report retains reciprocal rank fusion in this fixture.

The lead specified “The training split is never used to choose.” The gate reads the selected weight after tuning and checks it against the audit before loading the training split. The test exercises the gate with fixed tuning inputs. The measured default remains convex at 0.5.

## Resolved findings

### WR-01 (fixed): Floating-point subtraction changes the fold winner on tied gains

**File:** `bench/tune_fusion.py:94-96,115`

**Issue:** RNK-001 can select a smaller weight on a mathematical tie. I ran `tune` with five meetings per set and ten relevant spans per question. Every BEN-001 question had recalls of 0, 0.1 and 0.3 for RRF, weight 0 and weight 1 respectively. Every QMSum question had 0.5, 0.8 and 0.6. Other weights scored zero. Both objectives should equal (0.1, 0.2). The code compares (0.1, 0.2) against (0.09999999999999998, 0.19999999999999998) and selects 0 in all five folds instead of 1.

**Fix:** Compare exact rational gains from credited and relevant span counts. Keep the existing numeric report format. Add the swapped gains as a fold regression and assert that the larger weight wins.

**Re-review:** The tuner now recovers the credited count from recall and the number of relevant spans. It compares gains as fractions. The regression checks all five winners and the default. The smaller-gain fixture now uses ten spans so its fractional recalls are possible. The review found no remaining issues.

See 93-REVIEW-FIX.md for the explicit reciprocal rank fusion tests and their reasons.
