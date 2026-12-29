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
| English | 240 | 0.587500 | 0.725000 | +0.137500 | [+0.083333, +0.195833] |
| language: de | 15 | 0.333333 | 0.933333 | +0.600000 | [+0.266667, +0.866667] |
| language: es | 15 | 0.200000 | 1.000000 | +0.800000 | [+0.600000, +1.000000] |
| language: fr | 15 | 0.133333 | 0.933333 | +0.800000 | [+0.600000, +1.000000] |
| language: uk | 15 | 0.400000 | 0.933333 | +0.533333 | [+0.200000, +0.800000] |
| tag: cross-language | 54 | 0.055556 | 0.796296 | +0.740741 | [+0.629630, +0.851852] |
| tag: multi | 40 | 0.800000 | 1.000000 | +0.200000 | [+0.075000, +0.325000] |
| tag: paraphrase | 126 | 0.341270 | 0.500000 | +0.158730 | [+0.071429, +0.253968] |
| tag: speaker | 25 | 1.000000 | 1.000000 | +0.000000 | [+0.000000, +0.000000] |
| tag: time | 19 | 0.315789 | 0.263158 | -0.052632 | [-0.210526, +0.105263] |

## hash

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python bench/language_modes.py replay`

| Questions | Count | Multilingual recall@5 | English recall@5 | Gain | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 240 | 0.487500 | 0.583333 | +0.095833 | [+0.050000, +0.145833] |
| language: de | 15 | 0.266667 | 0.933333 | +0.666667 | [+0.400000, +0.866667] |
| language: es | 15 | 0.266667 | 0.866667 | +0.600000 | [+0.333333, +0.866667] |
| language: fr | 15 | 0.133333 | 0.866667 | +0.733333 | [+0.466667, +0.933333] |
| language: uk | 15 | 0.400000 | 0.866667 | +0.466667 | [+0.133333, +0.733333] |
| tag: cross-language | 54 | 0.240741 | 0.648148 | +0.407407 | [+0.240741, +0.555556] |
| tag: multi | 40 | 0.850000 | 1.000000 | +0.150000 | [+0.050000, +0.275000] |
| tag: paraphrase | 126 | 0.158730 | 0.285714 | +0.126984 | [+0.055556, +0.206349] |
| tag: speaker | 25 | 0.920000 | 0.920000 | +0.000000 | [+0.000000, +0.000000] |
| tag: time | 19 | 0.105263 | 0.105263 | +0.000000 | [+0.000000, +0.000000] |
