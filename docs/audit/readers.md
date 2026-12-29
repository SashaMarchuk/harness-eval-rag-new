# Readers audit

The current reader matched four of five synthetic exports. It rounded the first
Teams start down from 0.250 seconds to zero. The other readers matched all
their supported files. Each file contains two cues with millisecond timestamps.
Start times are whole seconds, rounded down, by rule SRC-011.

We used the published export formats. The synthetic cues use voice tags for Teams
and name prefixes for Zoom, Webex and Otter. Fireflies omits speaker labels.
The expected rows list speaker, start and end in seconds, then text.

See the [expected rows](../../tests/fixtures/exports/expected.json), [comparison.json](../../bench/results/readers/comparison.json) and [timings.json](../../bench/results/readers/timings.json).

| Export | Format source | Bytes | current ns | webvtt ns | pysrt ns | srt ns |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [fireflies.srt](../../tests/fixtures/exports/fireflies.srt) | [Fireflies](https://guide.fireflies.ai/articles/3319752033) | 112 | 76500 | — | 2704500 | 1424500 |
| [otter.srt](../../tests/fixtures/exports/otter.srt) | [Otter](https://help.otter.ai/hc/en-us/articles/11742706003735-Create-captions-subtitles-for-your-video) | 117 | 49125 | — | 31417 | 24834 |
| [teams.vtt](../../tests/fixtures/exports/teams.vtt) | [Microsoft Teams](https://learn.microsoft.com/en-us/graph/api/calltranscript-get) | 140 | 37709 | 3346541 | — | — |
| [webex.vtt](../../tests/fixtures/exports/webex.vtt) | [Webex](https://help.webex.com/en-us/article/ncqgl2y) | 117 | 30917 | 49541 | — | — |
| [zoom.vtt](../../tests/fixtures/exports/zoom.vtt) | [Zoom](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0064927) | 129 | 90625 | 37792 | — | — |

Each reader processes each supported file once. Timing covers parsing and field
comparison. The current reader loads before timing starts. Each alternative
imports its parser library during the first timed call.
The webvtt adapter skips SRT. The pysrt and srt adapters skip WebVTT.
A dash marks an unsupported format. Retrieval used the current reader for
those formats and for plain text, Word and JSON when unsupported.

| Reader | Source | Version | License | WebVTT | SRT | Total | Fallback files |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| current | [Source](../../src/mnv/ingest.py) | 0.1.0 | MIT | 2/3 | 2/2 | 4/5 (80%) | 0 |
| webvtt | [Source](https://github.com/glut23/webvtt-py) | 0.5.1 | MIT | 3/3 | — | 3/3 (100%) | 32 |
| pysrt | [Source](https://github.com/byroot/pysrt) | 1.1.2 | GPL-3.0 | — | 2/2 | 2/2 (100%) | 32 |
| srt | [Source](https://github.com/cdown/srt) | 3.5.3 | MIT | — | 2/2 | 2/2 (100%) | 32 |

## Retrieval on the synthetic set

All four runs used the hash embedder and all 240 questions. No weights were
downloaded. The runner counts extra bytes for the named parser distribution.

| Reader | Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| current | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| current | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| current | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| current | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| current | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| current | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| webvtt | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| webvtt | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| webvtt | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| webvtt | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| webvtt | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| webvtt | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| pysrt | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| pysrt | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| pysrt | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| pysrt | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| pysrt | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| pysrt | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| srt | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| srt | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| srt | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| srt | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| srt | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| srt | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |

| Record | Build s | p50 ms | p95 ms | Peak RSS bytes | Index bytes | Extra bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [current.json](../../bench/results/readers/current.json) | 0.802 | 20.843 | 38.366 | 134873088 | 3420160 | 0 |
| [webvtt.json](../../bench/results/readers/webvtt.json) | 1.707 | 21.871 | 44.741 | 140918784 | 3420160 | 66395 |
| [pysrt.json](../../bench/results/readers/pysrt.json) | 1.411 | 21.714 | 40.310 | 132153344 | 3420160 | 35449 |
| [srt.json](../../bench/results/readers/srt.json) | 1.376 | 20.903 | 37.629 | 138215424 | 3420160 | 55378 |

## Commands from the repository root ([manifest.json](../../bench/results/readers/manifest.json))

```sh
uv run --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --measure
uv run --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check
MNV_EMBEDDER=hash uv run python bench/run.py --area readers --candidate current --set tests/eval/bench --json
MNV_EMBEDDER=hash uv run --with webvtt-py==0.5.1 python bench/run.py --area readers --candidate webvtt --set tests/eval/bench --json
MNV_EMBEDDER=hash uv run --with pysrt==1.1.2 python bench/run.py --area readers --candidate pysrt --set tests/eval/bench --json
MNV_EMBEDDER=hash uv run --with srt==3.5.3 python bench/run.py --area readers --candidate srt --set tests/eval/bench --json
```
