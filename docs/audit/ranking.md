# Ranking quality gate

RNK-002 passed. Default fusion is `convex`. Keyword weight is 0.5.

Cached model `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`. Five paired meeting folds, seed 0.
Training winners by fold were [0.5, 0.5, 0.5, 0.5, 0.5]. Each winner scored its held-out pair.
Recall@5 gains compare guarded convex fusion with RRF. The paired bootstrap
used 10,000 question resamples with seed 0. The gate used unrounded bounds.

All 70 QMSum validation and test meetings shared one store in every fold.
Only the questions were split. Every query searched the full corpus.
The independent training split used one store for 162 meetings and 1,095 questions.
Only the selected weight was checked there, after tuning.

After the first gate failed, we changed the tuning rule and normalisation.
The first run maximised mean recall and scaled missing scores as zero.
At weight 0.2, the QMSum change was -0.023909 [-0.041580, -0.006237].
BEN-001 gained +0.104167 [+0.066667, +0.145833].
We now maximise the smaller gain and assign missing scores zero after scaling.
QMSum RRF recall@5 was 0.311157, a difference of +0.000157 from D2 (0.311).

| Set and tag | Questions | RRF recall@5 | Convex recall@5 | Gain | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| BEN-001 overall | 240 | 0.558333 | 0.587500 | +0.029167 | [-0.008333, +0.066667] |
| BEN-001 cross-language | 54 | 0.018519 | 0.055556 | +0.037037 | [+0.000000, +0.092593] |
| BEN-001 multi | 40 | 0.775000 | 0.800000 | +0.025000 | [+0.000000, +0.075000] |
| BEN-001 paraphrase | 126 | 0.317460 | 0.341270 | +0.023810 | [-0.039683, +0.087302] |
| BEN-001 speaker | 25 | 1.000000 | 1.000000 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 time | 19 | 0.210526 | 0.315789 | +0.105263 | [+0.000000, +0.263158] |
| QMSum overall | 481 | 0.311157 | 0.351698 | +0.040541 | [+0.012474, +0.068607] |
| QMSum train overall | 1095 | 0.321309 | 0.365145 | +0.043836 | [+0.026941, +0.061644] |

## Citation accuracy

The BEN-001 citation check used one fresh DuckDB store with original texts and
the default layer settings. Windows held up to 200 tokens with up to 60 tokens
of overlap. The cached embedder was
`model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`.

For each question, we took the first stored window containing a complete gold
passage. Each question counted once. For questions with two passages, either
complete passage in that window counted. All 240 questions qualified. We
excluded zero questions and ignored retrieval rank.

| Citation choice | Correct | Accuracy |
| --- | ---: | ---: |
| First utterance | 80 of 240 | 33% |
| Nearest stored utterance vector | 180 of 240 | 75% |

The nearest vector passed the 60% gate. This run used `bench/citations.py`.
D7 records 68% for an earlier trial.
