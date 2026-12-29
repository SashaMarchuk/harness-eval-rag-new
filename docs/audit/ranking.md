# Ranking quality gate

RNK-002 failed. Default fusion is `rrf`. Keyword weight is 1.0.

Cached model `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`. Five paired meeting folds, seed 0.
Training winners by fold were [0.2, 0.2, 0.2, 0.2, 0.2]. Each winner scored its held-out pair.
Recall@5 gains compare guarded convex fusion with RRF. The paired bootstrap
used 10,000 question resamples with seed 0. The gate used unrounded bounds.

All 70 QMSum validation and test meetings shared one store in every fold.
Only the questions were split. Every query searched the full corpus.
QMSum RRF recall@5 was 0.311157, a difference of +0.000157 from D2 (0.311).

| Set and tag | Questions | RRF recall@5 | Convex recall@5 | Gain | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| BEN-001 overall | 240 | 0.558333 | 0.662500 | +0.104167 | [+0.066667, +0.145833] |
| BEN-001 cross-language | 54 | 0.018519 | 0.018519 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 multi | 40 | 0.775000 | 0.775000 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 paraphrase | 126 | 0.317460 | 0.500000 | +0.182540 | [+0.111111, +0.253968] |
| BEN-001 speaker | 25 | 1.000000 | 1.000000 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 time | 19 | 0.210526 | 0.473684 | +0.263158 | [+0.105263, +0.473684] |
| QMSum overall | 481 | 0.311157 | 0.287249 | -0.023909 | [-0.041580, -0.006237] |
