---
phase: 93-score-fusion-and-language-guard
verified: 2026-12-29T06:56:04Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/93-score-fusion-and-language-guard/93-01-PLAN.md",".planning/phases/93-score-fusion-and-language-guard/93-01-SUMMARY.md",".planning/phases/93-score-fusion-and-language-guard/93-02-PLAN.md",".planning/phases/93-score-fusion-and-language-guard/93-02-SUMMARY.md",".planning/phases/93-score-fusion-and-language-guard/93-03-PLAN.md",".planning/phases/93-score-fusion-and-language-guard/93-03-SUMMARY.md","README.md","bench/candidates/embeddings/current.py","bench/compare.py","bench/results/embeddings/current.json","bench/test_compare.py","bench/test_tune_fusion.py","bench/tune_fusion.py","docs/audit/baseline.json","docs/audit/fusion-tuning.json","docs/audit/language-modes.json","docs/audit/language-modes.md","docs/audit/ranking.md","openspec/changes/ranking-for-every-language/design.md","openspec/changes/ranking-for-every-language/specs/benchmark/spec.md","openspec/changes/ranking-for-every-language/specs/semantic-search/spec.md","src/mnv/answer.py","src/mnv/config.py","src/mnv/find.py","tests/test_cli_find.py","tests/test_config.py","tests/test_config_docs.py","tests/test_cross_language.py","tests/test_find.py","tests/test_http_access.py","tests/test_language_modes.py","tests/test_mcp_retrieval.py","tests/test_mcp_search_payload.py","tests/test_question_mcp.py"]
covered_digest: "v4:sha256:9fbb6b3f8c868a70daf43103016b30780d693fbc2b919940b258449e19f44b8b"
behavior_unverified: 0
overrides_applied: 0
human_verification: []
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 93 verification

**Goal** — Score fusion and language guard. Initial verification at 2026-12-29T02:19:44Z.

## Observable truths

| Plan | Scope | Status | Evidence |
| --- | --- | --- | --- |
| 93-01 | SEM-003 | Verified | Search and CLI tests checked 0.65, raw scores, ties, missing values, rank limits and language boundaries. Faros ranked first with the former expected failure marker removed. |
| 93-02 | RNK-001 and SEM-003 | Verified | The two hash files matched byte for byte in the fixture. The two-meeting test changed recall from 1 to 0 for the first meeting when the second entered the store. All five recorded winners were 0.5. |
| 93-03 | RNK-002, SEM-003 and BEN-002 | Verified | Five gate comparisons cleared their bounds. The mode refresh test wrote both modes. The live hash run matched both recorded floor inputs. |

The second lead decision supersedes the earlier summaries and the “Both sets count” label in 93-VALIDATION.md. The third lead decision states “the gate result (convex, 0.5) is accepted.” The loader, README and audit agree.

## Required artifacts and data flow

All five artifacts passed GSD's artifact checks. The generic link matcher missed three Python imports. Direct source checks and execution confirmed the links below.

| Source | Target | Evidence |
| --- | --- | --- |
| src/mnv/find.py | src/mnv/config.py | SearchSettings reaches search and combine at lines 503–509. The CLI and answer paths pass the active settings. |
| bench/tune_fusion.py | src/mnv/find.py | evaluate calls rank_candidates and combine on a shared store and scores the top five against gold spans. |
| bench/compare.py | bench/tune_fusion.py | ranking_report calls datasets and tune. finish_ranking checks the recorded weight before the separate training evaluation. |

The index supplies BM25 and dot products. Lines 252–291 of find.py gather the union and preserve raw metadata. Lines 295–322 scale present scores and merge results. Lines 547–566 retain indexed text before projection. The HTTP server resolves grants at lines 199–211 and applies request filters at lines 71–84. MCP selects allowed stores before search at lines 196–209. Its score comes from hit.fused.

The tuning command writes fusion-tuning.json. Both grids contain 11 weights. The fold records contain both held-out values. The recorded 0.5 grid means match the ranking report. The gate uses 10,000 paired draws with seed 0. The report includes the first failed result, revised methods and the difference of +0.000157 from the D2 reference.

## Requirements coverage

| ID | Evidence |
| --- | --- |
| SEM-003 | test_convex_across_stores, test_missing_score_after_scaling, test_language_guard, test_convex_ties_and_constant_range, test_fusion_arithmetic and test_ranking_defaults. The CLI default test checked 1.0. The RRF example gave 1/61 + 1/63 above 2/62. |
| RNK-001 | test_smaller_gain_wins, test_paired_folds, test_connected_groups, test_default_weight_tie, test_hash_repeatable and test_other_meeting_competes_for_top_five. The tuning code checks the pinned digests and uses one store for all validation and test questions. |
| RNK-002 | test_gate_pairs, test_gate_boundary, test_independent_training_check and test_modes_measured_again. The training evaluation uses only the selected weight. Both model and hash reports have ten groups with both modes. |
| BEN-002 | test_headroom, test_ci_floors, test_floor_equality and test_independent_regressions. The recorded model recall was 0.5875. The live hash run over 240 questions returned recall@5 0.4875 and mrr@10 0.4085896164021164. Both floors passed. |

No orphaned phase requirements. The weekly QLT-003 runner was unchanged. Phase 94 owns RNK-003.

## Behavioral checks

Each row below ran separately with `nice -n 10 .venv/bin/python -m pytest -q`.

| Test | Result |
| --- | --- |
| tests/test_find.py::test_ranked_detection_limit | 3 passed. Inputs of 50, 51 and 1,000 gave 50, 51 and 100 union entries and detector calls. Each list stopped at 50. |
| tests/test_find.py::test_convex_across_stores | Passed. The higher-scoring store placed both hits first. |
| tests/test_find.py::test_fusion_arithmetic | Passed. The unrounded scores determined order. |
| tests/test_cross_language.py::test_perfect_cross_language_match_should_rank_first | Passed normally. |
| bench/test_tune_fusion.py::test_smaller_gain_wins | Passed. The two-set winner was 0.5. |
| bench/test_tune_fusion.py::test_other_meeting_competes_for_top_five | Passed. |
| bench/test_tune_fusion.py::test_hash_repeatable | Passed. |
| bench/test_compare.py::test_gate_boundary | 5 passed. Equality failed and an increase of 0.000001 passed in each case. |
| tests/test_language_modes.py::test_modes_measured_again | Passed. The unchanged decision preserved the previous file. |
| tests/test_http_access.py::test_default_scores_use_only_readable_stores | Passed. All three users matched their restricted servers with and without explicit collections. The board held both highest raw scores. The comparison covered ordered hits, scores, answers and provider inputs. |

The earlier integration run passed 24 focused tests, Ruff and 27 strict OpenSpec checks.

A separate search probe over 43 synthetic meetings crossed question confidence 0.399, 0.400 and 0.401 with item confidence 0.899, 0.900 and 0.901. All nine scores matched. Both thresholds met gave 1.0. Other pairs gave 0.5. The configuration accepted 0 and 1 and rejected −0.1 and 1.1.

## Audit checks

I recalculated all eight reported gains from the two recall columns within rounding tolerance. The five lower bounds were −0.008333 overall, 0 for speaker, 0 for time, +0.012474 for QMSum validation and test and +0.026941 for training. The validation and test comparison covered 481 questions. The separate training check covered 1,095. Both cleared zero. The three synthetic bounds cleared −0.02.

## Test quality audit

| Files | Scope | Active | Skipped | Circular | Assertion level |
| --- | --- | --- | --- | --- | --- |
| test_find, test_cli_find, test_cross_language | SEM-003 | Yes | 0 | 0 | Values and order |
| test_config, test_config_docs | SEM-003 | Yes | 0 | 0 | Loader and table parity |
| test_tune_fusion | RNK-001 | Yes | 0 | 0 | Independent winners and repeatability |
| test_compare, test_language_modes | RNK-002 | Yes | 0 | 0 | Thresholds and publication |
| test_benchmark | BEN-002 | Yes | 0 | 0 | Independent regressions |
| test_http_access | Access isolation | Yes | 0 | 0 | Full response parity |

No disabled scenario tests, circular expectations or insufficient assertions. Byte comparison tests reproducibility. The separate winner fixture checks correctness. The explicit RRF controls and their reasons appear in 93-REVIEW-FIX.md.

## Decision coverage

No CONTEXT.md - nothing to check.

## Probe execution and anti-patterns

No phase scripts were declared. The named tests and direct probes above exercised the code. The three-dot diff passed whitespace checks. No unresolved debt markers or placeholder implementations surfaced.

## Advisory

None.

## Human verification and gaps

No manual checks or gaps identified for the phase.

## Independent boundary checks

The direct `hits_for_store` probe used opposing score orders. Each list retained 50 entries for inputs of 50, 51, 100, 101 and 1,000. The union sizes were 50, 51, 100, 100 and 100.

The `find` probe used 43 synthetic meetings and a detector stub. Across all nine pairs of question confidence (0.399, 0.400, 0.401) and item confidence (0.899, 0.900, 0.901), the top vector-only hit scored 1.0 when both thresholds held and 0.5 otherwise.

Six synthetic transcripts each supplied 600 turns. Speaker lines, paragraphs, WebVTT, SRT, Whisper JSON and DOCX all returned the target passage in the first five hits. The probe used local hash indexing and the default search settings.

## Prior full runs and integration evidence

The pinned QMSum validation, test and train files matched all three digests in bench/qmsum.py. Two runs of `MNV_EMBEDDER=hash uv run --offline --locked python bench/tune_fusion.py --qmsum DIR --output FILE` produced identical bytes by `cmp`. The hash-only weight was 1.0. The cached-model audit supplied the configured weight.

`nice -n 10 uv run --offline --locked pytest -q` passed 4,180 tests with two dependency warnings. The default marker excluded five real-model tests. The README table check and both language-mode floor checks passed.

`nice -n 10 env HF_HUB_OFFLINE=1 uv run --offline --locked python bench/compare.py --ranking --qmsum DIR` passed. The output matched docs/audit/ranking.md byte for byte. The lower bounds were +0.012474 on QMSum validation and test, +0.026941 on training, −0.008333 on BEN-001 overall and 0 on both speaker and time. All five folds selected 0.5.

## Earlier verification after integration

The full offline suite passed 4,200 tests with five model tests deselected and two dependency warnings. I ran `nice -n 10 env HF_HUB_OFFLINE=1 uv run --offline --locked pytest -q`. Ruff passed with `uv run --offline --locked ruff check .`. All 27 checks passed with `nice -n 10 openspec validate --all --strict`.

At 2026-12-29T04:18:03Z, I checked the latest weight selection, the three plans and the current source. The prior full runs above are historical evidence. The machine rule excludes real meeting data, so I checked the recorded QMSum results without ingesting the corpus again. No raw split files were present in this worktree.

- RNK-001. The new `test_equal_gains_choose_larger_weight` passed. I independently calculated both objectives for five questions per set with ten spans each. The two candidates tied at exactly 1/10 and 1/5. All five folds chose 1.0. The `test_smaller_gain_wins` fixture still chose 0.5. The two hash fixture outputs matched. The other-meeting competition test passed.
- SEM-003. I reran the ranked detection limit, pooled score, missing score, tie, language guard and reciprocal arithmetic tests. All passed. The CLI checked the question threshold at 0.399, 0.400 and 0.401. The loading and configuration table tests passed, including the 0 and 1 endpoints and the −0.1 and 1.1 rejection cases. The former expected failure passed normally.
- RNK-002. The gate, paired questions, mode refresh and hash replay checks passed. I checked all eight recorded gains against the recall columns and the five gate bounds against the decision. The two 11-point grids agree with the reported 0.5 recall values. All five audit folds chose 0.5. Both mode reports include ten groups. The lead accepted this result.
- BEN-002. A fresh hash evaluation of the 240 synthetic questions returned recall@5 0.4875 and mrr@10 0.4085896164021164. Both matched the baseline exactly. The floor checks passed. For each metric separately, the live floor function accepted a drop of 0.02 and rejected 0.0201.
- Access checks. The default test passed for all three users. The board led both raw lists. Full and restricted configurations returned identical ordered search hits, scores, answers and provider inputs with and without explicit collection selection.

I ran each named test with `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q FILE::TEST`. The hash replay took 14.65 seconds as a separate benchmark check. The three-dot diff passed `git diff --check`.

A fresh direct probe gave 50 keyword and 50 vector entries at each input size of 50, 51, 100, 101 and 1,000. The union and detector counts were 50, 51, 100, 100 and 100. A second probe used 43 synthetic meetings and a vector-only hit. Its score was 0.3152543048151872 for the four pairs meeting both confidence thresholds and 0.1576271524075936 for the other five. Each of six independent 600-turn transcripts yielded 600 utterances and the target at rank 1. The readers were speaker lines, paragraphs, WebVTT, SRT, Whisper JSON and DOCX.

## Previous verification

At 2026-12-29T05:24:10Z, I reviewed the three-dot diff and checked the new regression against RNK-002. The lead specified “The training split is never used to choose.” The call in `ranking_report` finishes tuning before `finish_ranking` checks the audit weight and invokes `independent_check`. The training loader checks its own digest and passes only the selected weight to `evaluate`. No training rows enter the five folds.

I ran each named case separately with `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q FILE::TEST`. All passed.

| Test | Observed |
| --- | --- |
| bench/test_tune_fusion.py::test_independent_training_check | 1 passed. Three synthetic meetings entered one index. Three queries each ran once. The six ranking calls split evenly between 0.7 and RRF. The fixture intercepted the model2vec request and indexed with hash. Both recalls were 1.0. The zero lower bound retained RRF. |
| bench/test_compare.py::test_gate_boundary | 5 passed. Each equality failed and each increment of 0.000001 passed. |
| bench/test_tune_fusion.py::test_equal_gains_choose_larger_weight | 1 passed. Both objective pairs were exactly (1/10, 1/5). All five folds selected 1.0. |
| tests/test_find.py::test_ranked_detection_limit | 3 passed. The detector saw only the union. |
| tests/test_http_access.py::test_default_scores_use_only_readable_stores | 1 passed. Both request variants matched for each role. Board led both score lists and was forbidden to two users. |
| tests/test_cli_find.py::test_cli_convex | 3 passed. Item detection started at question confidence 0.400. |
| tests/test_config.py::test_search_settings and test_invalid_search | 9 passed. The loader accepted 0 and 1 and rejected −0.1 and 1.1. |
| tests/test_benchmark.py::test_floor_equality and test_independent_regressions | 3 passed. Both metrics were checked separately. |

I also reran the other named scenario tests in the table above, the README configuration table test and the metadata order check. The two temporary hash reports matched. The mode fixture published both modes. The cross-language regression passed normally.

A direct Python probe called `hits_for_store` with opposing score orders and counted both membership flags, detector calls and the length of `combine(..., 5)`.

| Candidates | Keyword | Vector | Union | Detections | Returned |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 5 | 5 | 5 | 5 | 5 |
| 6 | 6 | 6 | 6 | 6 | 5 |
| 50 | 50 | 50 | 50 | 50 | 5 |
| 51 | 50 | 50 | 51 | 51 | 5 |
| 100 | 50 | 50 | 100 | 100 | 5 |
| 101 | 50 | 50 | 100 | 100 | 5 |
| 1,000 | 50 | 50 | 100 | 100 | 5 |

Direct calls to `tune` with five and six meetings per set returned five folds and 11 grid entries in each run. Each question appeared once in the held-out rows. The audit contained five 0.5 winners. I recalculated all eight gains to within 0.0000015 of the rounded differences. Each gain lay inside its interval. All five gate bounds cleared their thresholds. Both published mode runs contained ten groups with both mode columns. The lead accepted the measured result. I used the earlier recorded corpus runs under the machine rule excluding real meeting data.

GSD verified all five declared artifacts. The path matcher missed all three Python imports. I verified the imports and calls in the source and exercised each link through the named tests. The three-dot whitespace check passed. The debt marker scan found no matches. No new gaps or human checks surfaced.

## Integration verification

At 2026-12-29T06:56:04Z, I checked the merged branch against all three plans and the current OpenSpec scenarios. The three-dot diff selected the earlier finalization commit as its base. It showed the phase 93 review and unrelated phase 96 files. No covered source, test or audit file changed since that base. The GSD fingerprint matched the previous verification. All five artifacts passed. The generic link matcher missed the three Python imports again. I traced the live calls and verified them with tests. The whitespace and debt marker checks found no issues.

I ran each named test separately with `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q FILE::TEST`. All 51 cases passed across 30 named tests.

| Scope | Tests | Evidence |
| --- | --- | --- |
| SEM-003 | test_convex_across_stores, test_missing_score_after_scaling, test_language_guard, test_convex_ties_and_constant_range, test_fusion_arithmetic, test_ranked_detection_limit | The score was 0.65. Both hits from the stronger store came first. The vector-only item scored 0.5. All six guard cases passed. The union sizes were 50, 51 and 100. |
| SEM-003 | test_cli_convex, test_default_reads_every_collection_in_order, test_search_settings, test_invalid_search, test_ranking_defaults, test_readme_configuration_table_matches_loader | The CLI threshold cases passed. The loader accepted 0 and 1 and rejected −0.1 and 1.1. The configuration table matched convex and 0.5. |
| SEM-003 | test_perfect_cross_language_match_should_rank_first, test_sem_003_keyword_matches_displace_perfect_cross_language_match | The former expected failure passed normally. The reciprocal ranking control passed separately. |
| RNK-001 | test_smaller_gain_wins, test_equal_gains_choose_larger_weight, test_paired_folds, test_connected_groups, test_default_weight_tie, test_hash_repeatable, test_other_meeting_competes_for_top_five | The smaller-gain fixture picked 0.5. The tie fixture picked 1.0. The two hash files matched. The second meeting displaced the first meeting’s passage. |
| RNK-002 | test_independent_training_check, test_gate_pairs, test_gate_boundary, test_modes_measured_again | Three training queries used one index and six ranking calls. The zero gain retained RRF. All five threshold cases passed. The mode fixture published both modes after the simulated change. |
| BEN-002 | test_headroom, test_floor_equality, test_independent_regressions | Model recall was 0.5875. Each floor accepted a drop of 0.02 and rejected 0.0201. |
| Integration | test_default_scores_use_only_readable_stores, test_mixed_collection_links | Three users matched restricted servers for both request forms. Board had the highest raw scores on both lists. Mixed collection links passed. |

The MCP handler passes only selected stores to search. The HTTP answer handler filters grants and requested collections before retrieval. Both answer paths use the configured ranking. Context keys are assigned after ranking and preserve distinct windows with the same ID.

I read the audit files with Python and recalculated all eight gains. Each matched within 0.0000015 and lay inside its interval. The five bounds were −0.008333, 0, 0, +0.012474 and +0.026941 for BEN-001 overall, speaker, time, QMSum validation and test, and QMSum training respectively. All five cleared their thresholds. The two grids each contained 11 weights. All five folds chose 0.5. Both mode runs had ten groups. Their multilingual recall values matched the model and hash baselines.

The machine rule excludes real meeting data. I used the earlier recorded corpus measurements and reran the synthetic checks. The lead stated “the gate result (convex, 0.5) is accepted.” No new gaps or human checks surfaced.

I also ran direct probes with `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -`. The two lists contained the expected IDs at 50 and 51 candidates. With opposite score orders, each list held 50 items at 100, 101 and 10,000 candidates. The detector saw exactly 100 items in each run. A limit of five returned five hits for both five and six candidates.

The guarded score was 0.75 at item confidence 0.899 and 0.5 at both 0.900 and 0.901. With the rank constant at 60, the two scores were 0.0322664585 and 0.0322580645. A separate process used 61 as a control and returned 0.0317540323 and 0.0317460317. The configured constant was 60.

With five and six synthetic meetings per set, `tune` returned five folds and 11 weights each time. Every question appeared once in the held-out rows.
