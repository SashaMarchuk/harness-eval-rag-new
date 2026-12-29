# Ranking quality gate

RNK-002 failed. Default fusion is `rrf`. Keyword weight is 0.7.

Cached model `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`. Five paired meeting folds, seed 0.
Training winners by fold were [0.2, 0.2, 0.2, 0.4, 0.2]. Each winner scored its held-out pair.
Recall@5 gains compare guarded convex fusion with RRF. The paired bootstrap
used 10,000 question resamples with seed 0. The gate used unrounded bounds.

| Set and tag | Questions | Gain | 95% interval |
| --- | ---: | ---: | --- |
| BEN-001 overall | 240 | +0.091667 | [+0.054167, +0.129167] |
| BEN-001 cross-language | 54 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 multi | 40 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 paraphrase | 126 | +0.158730 | [+0.095238, +0.230159] |
| BEN-001 speaker | 25 | +0.000000 | [+0.000000, +0.000000] |
| BEN-001 time | 19 | +0.210526 | [+0.052632, +0.421053] |
| QMSum overall | 481 | +0.007277 | [-0.015246, +0.030146] |
