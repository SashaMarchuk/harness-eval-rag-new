# Local translation benchmark

Selected `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa` at `6b03579ab477751c0642fa61cdc57a56bdfce2a1`. It had the highest mean chrF among eligible models under [D3](../../openspec/changes/translate-to-english/design.md#d3-choosing-the-local-model). We used the unrounded scores for selection.

| Model | Revision | License | Spanish | French | German | Ukrainian | Mean chrF | Kept | Preserved | CPU s/1,000 words | Download bytes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Helsinki-NLP/opus-mt-mul-en` | `848eae0c1676cfce9bb791c200e8228e5a6396ff` | apache-2.0 | 52.0842 | 58.4657 | 56.8829 | 50.5324 | 54.4913 | 24/27 | 88.89% | 1.10 | 313,309,691 |
| `Helsinki-NLP/opus-mt-ine-en` | `0e2ead270e622e2ffeca3abec011e4f8f987af14` | apache-2.0 | 54.4515 | 61.6944 | 60.1302 | 54.3681 | 57.6611 | 25/27 | 92.59% | 1.00 | 307,028,748 |
| `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa` | `6b03579ab477751c0642fa61cdc57a56bdfce2a1` | apache-2.0 | 58.2290 | 66.6756 | 66.4923 | 62.7090 | 63.5265 | 26/27 | 96.30% | 2.25 | 924,864,322 |

## Inputs

We used the full FLORES-200 devtest set from Meta AI through [MTEB](https://huggingface.co/datasets/mteb/flores/raw/69edd3336d102dd184dd531b57defac6c9c60c8f/README.md) at revision `69edd3336d102dd184dd531b57defac6c9c60c8f` under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Each source language had 1,012 sentences aligned with English references. The [input manifest](../../bench/translation_inputs.json) lists the files, SHA-256 checksums, byte counts and language routes. The benchmark verifies cached files before use.

The [project cases](../../tests/eval/translation/cases.json) contain synthetic sentences with annotated names, numbers, amounts, dates and code. We counted exact matches within each sentence, including case and repeated occurrences.

The Helsinki-NLP model cards list Apache-2.0. [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT/blob/master/README.md) lists the original Tatoeba Challenge models under CC BY 4.0.

- `mul` [Model card](https://huggingface.co/Helsinki-NLP/opus-mt-mul-en/raw/848eae0c1676cfce9bb791c200e8228e5a6396ff/README.md) · [Original weights](https://object.pouta.csc.fi/Tatoeba-MT-models/mul-eng/opus2m-2020-08-01.zip) · [Result](../../bench/results/translation/mul.json)
- `ine` [Model card](https://huggingface.co/Helsinki-NLP/opus-mt-ine-en/raw/0e2ead270e622e2ffeca3abec011e4f8f987af14/README.md) · [Original weights](https://object.pouta.csc.fi/Tatoeba-MT-models/ine-eng/opus2m-2020-08-01.zip) · [Result](../../bench/results/translation/ine.json)
- `big` [Model card](https://huggingface.co/Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa/raw/6b03579ab477751c0642fa61cdc57a56bdfce2a1/README.md) · [Original weights](https://object.pouta.csc.fi/Tatoeba-MT-models/ine-deu+eng+fra+por+spa/opusTCv20230926max50+bt+jhubc_transformer-big_2024-05-30.zip) · [Result](../../bench/results/translation/big.json)

## Run

The lead repeated the full FLORES benchmark with Transformers 5.27.0, torch 2.9.1 and huggingface-hub 2.6.0 and got the same four chrF scores and 26 of 27 protected tokens as with Transformers 4.57.3. The lead repeated the full FLORES benchmark with torch 2.14.1, Transformers 5.27.0 and huggingface-hub 2.6.0 and matched all four chrF scores and 26 of 27 protected tokens.

We used an Apple M4 Pro (Darwin, arm64) with Python 3.13.18, 4 CPU threads and batches of 32. Greedy decoding used one beam and a limit of 256 new tokens. We warmed up with 32 sentences per language. The timer covered translation of 92,640 source words, including tokenization and decoding. Download bytes count each model file once.

SacreBLEU corpus chrF signature `nrefs:1|case:mixed|eff:yes|nc:6|nw:0|space:no|version:2.5.1`. Each worker ran with temporary dependencies checked against PyPI.

```sh
uv run python bench/translation.py
```

The command runs each model with `uv run --locked --with transformers==4.57.3 --with torch==2.9.1 --with sentencepiece==0.2.1 --with sacrebleu==2.5.1 --with pyarrow==22.0.0`. The first run downloads public files into the directory set by `TRANSLATION_CACHE`. The default is `~/.cache/mnv/translation`.

## Repeat

We ran the selected model again in a separate output directory with `UV_OFFLINE=1` and `HF_HUB_OFFLINE=1`.

```sh
uv run python bench/translation.py --candidate big --output-dir ../../orch/205/repeat
```

All fields matched exactly except elapsed time and the speed derived from it. Both runs translated 92,640 source words.

| Run | Elapsed seconds | CPU s/1,000 words |
| --- | ---: | ---: |
| Original | 208.540215 | 2.251082 |
| Repeat | 213.497677 | 2.304595 |

## Long utterances on CPU

On 2026-12-28 we ran the local adapter offline with the selected revision `6b03579ab477751c0642fa61cdc57a56bdfce2a1`. We verified the cached files against the input manifest. We repeated the check on macOS with four CPU threads, torch 2.14.1, Transformers 5.27.0 and huggingface-hub 2.6.0.

For each language we replaced `{}` with each integer from 101 through 140 in order. We joined the 40 sentences with spaces and passed the result to the adapter in one call. We checked each English sentence against its source for the box number and the fact that the box was empty.

| Language | Source sentence | Matched in order |
| --- | --- | ---: |
| Spanish | La caja número {} está vacía. | 40/40 |
| French | La boîte numéro {} est vide. | 40/40 |
| German | Die Kiste Nummer {} ist leer. | 40/40 |
| Ukrainian | Коробка номер {} порожня. | 40/40 |

All four calls returned the same English text.

> Box number 101 is empty. Box number 102 is empty. Box number 103 is empty. Box number 104 is empty. Box number 105 is empty. Box number 106 is empty. Box number 107 is empty. Box number 108 is empty. Box number 109 is empty. Box number 110 is empty. Box number 111 is empty. Box number 112 is empty. Box number 113 is empty. Box number 114 is empty. Box number 115 is empty. Box number 116 is empty. Box number 117 is empty. Box number 118 is empty. Box number 119 is empty. Box number 120 is empty. Box number 121 is empty. Box number 122 is empty. Box number 123 is empty. Box number 124 is empty. Box number 125 is empty. Box number 126 is empty. Box number 127 is empty. Box number 128 is empty. Box number 129 is empty. Box number 130 is empty. Box number 131 is empty. Box number 132 is empty. Box number 133 is empty. Box number 134 is empty. Box number 135 is empty. Box number 136 is empty. Box number 137 is empty. Box number 138 is empty. Box number 139 is empty. Box number 140 is empty.
