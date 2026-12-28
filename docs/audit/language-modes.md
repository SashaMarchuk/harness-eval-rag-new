# Retrieval by language mode

English remains the default for new stores.

Each pair uses the same questions, meetings and embedder. Gain is English-mode recall@5 minus multilingual recall@5, averaged over questions. The 95% interval uses 10,000 paired bootstrap resamples with seed 0 and the 2.5th and 97.5th percentiles.

Measured 2026-12-29 on Darwin 25.5.0 arm64 with Python 3.13.18.
Translator `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa@6b03579ab477751c0642fa61cdc57a56bdfce2a1` (adapter 3).
Cached embedder `minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`. The hash run replays recorded translations.

Versions duckdb 2.0.1, numpy 2.5.5, py3langid 0.4.0, model2vec 0.12.1, torch 2.14.1, transformers 5.27.0, sentencepiece 0.2.1.
The JSON report lists SHA-256 hashes for all inputs and recorded replies.

Milestone 14 will address the recall@5 loss for the `time` tag.

## model2vec

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --extra translate python bench/language_modes.py record`

| Questions | Count | Multilingual recall@5 | English recall@5 | Gain | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 240 | 0.558333 | 0.687500 | +0.129167 | [+0.070833, +0.187500] |
| language: de | 15 | 0.333333 | 0.933333 | +0.600000 | [+0.333333, +0.866667] |
| language: es | 15 | 0.200000 | 1.000000 | +0.800000 | [+0.600000, +1.000000] |
| language: fr | 15 | 0.266667 | 0.866667 | +0.600000 | [+0.333333, +0.866667] |
| language: uk | 15 | 0.466667 | 0.866667 | +0.400000 | [+0.000000, +0.733333] |
| tag: cross-language | 54 | 0.018519 | 0.814815 | +0.796296 | [+0.685185, +0.888889] |
| tag: multi | 40 | 0.775000 | 1.000000 | +0.225000 | [+0.100000, +0.350000] |
| tag: paraphrase | 126 | 0.317460 | 0.428571 | +0.111111 | [+0.015873, +0.206349] |
| tag: speaker | 25 | 1.000000 | 1.000000 | +0.000000 | [+0.000000, +0.000000] |
| tag: time | 19 | 0.210526 | 0.105263 | -0.105263 | [-0.263158, +0.000000] |

## hash

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python bench/language_modes.py replay`

| Questions | Count | Multilingual recall@5 | English recall@5 | Gain | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 240 | 0.470833 | 0.570833 | +0.100000 | [+0.050000, +0.154167] |
| language: de | 15 | 0.266667 | 0.866667 | +0.600000 | [+0.266667, +0.866667] |
| language: es | 15 | 0.200000 | 0.800000 | +0.600000 | [+0.333333, +0.866667] |
| language: fr | 15 | 0.333333 | 0.866667 | +0.533333 | [+0.266667, +0.800000] |
| language: uk | 15 | 0.533333 | 0.866667 | +0.333333 | [+0.000000, +0.666667] |
| tag: cross-language | 54 | 0.000000 | 0.629630 | +0.629630 | [+0.500000, +0.759259] |
| tag: multi | 40 | 0.775000 | 0.900000 | +0.125000 | [-0.025000, +0.275000] |
| tag: paraphrase | 126 | 0.182540 | 0.301587 | +0.119048 | [+0.039683, +0.206349] |
| tag: speaker | 25 | 0.920000 | 0.920000 | +0.000000 | [+0.000000, +0.000000] |
| tag: time | 19 | 0.210526 | 0.105263 | -0.105263 | [-0.263158, +0.000000] |
