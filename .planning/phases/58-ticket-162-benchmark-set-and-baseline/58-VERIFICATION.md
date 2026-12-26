---
phase: 58-ticket-162-benchmark-set-and-baseline
verified: 2026-12-26T08:42:09Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/58-ticket-162-benchmark-set-and-baseline/58-01-PLAN.md",".planning/phases/58-ticket-162-benchmark-set-and-baseline/58-01-SUMMARY.md","docs/audit/baseline.json","tests/eval/bench/README.md","tests/eval/bench/answer-gold.jsonl","tests/eval/bench/meetings/baeckerei.txt","tests/eval/bench/meetings/book-counter.json","tests/eval/bench/meetings/bottle-plant.txt","tests/eval/bench/meetings/brass-rehearsal.srt","tests/eval/bench/meetings/canal-lock.txt","tests/eval/bench/meetings/ceramic-line.txt","tests/eval/bench/meetings/ceramica.txt","tests/eval/bench/meetings/clay-studio.txt","tests/eval/bench/meetings/costumes.vtt","tests/eval/bench/meetings/faros.srt","tests/eval/bench/meetings/glass-show.json","tests/eval/bench/meetings/harbor-east.srt","tests/eval/bench/meetings/harbor-west.vtt","tests/eval/bench/meetings/hill-radio.txt","tests/eval/bench/meetings/huerto.json","tests/eval/bench/meetings/ice-core.srt","tests/eval/bench/meetings/indoor-league.json","tests/eval/bench/meetings/kanu.txt","tests/eval/bench/meetings/lamp-assembly.vtt","tests/eval/bench/meetings/library-loans.txt","tests/eval/bench/meetings/market-stall.vtt","tests/eval/bench/meetings/mural-planning.vtt","tests/eval/bench/meetings/north-garden.txt","tests/eval/bench/meetings/oak-school.txt","tests/eval/bench/meetings/orchard-frost.json","tests/eval/bench/meetings/otter-count.vtt","tests/eval/bench/meetings/pine-school.json","tests/eval/bench/meetings/pottery-kiln.srt","tests/eval/bench/meetings/reef-dive.txt","tests/eval/bench/meetings/river-relay.srt","tests/eval/bench/meetings/roof-solar.json","tests/eval/bench/meetings/ruches.txt","tests/eval/bench/meetings/shadow-puppets.txt","tests/eval/bench/meetings/shoe-shop.srt","tests/eval/bench/meetings/south-garden.vtt","tests/eval/bench/meetings/sternwarte.json","tests/eval/bench/meetings/swim-trials.txt","tests/eval/bench/meetings/trail-cycling.txt","tests/eval/bench/meetings/velos.srt","tests/eval/bench/meetings/winter-shelter.vtt","tests/eval/bench/retrieval-gold.jsonl","tests/test_benchmark.py"]
covered_digest: "v4:sha256:2d57ffa6ecb5f0fe69042fc23a8f1552a53fa6e34c48ab5846acf6ef55838d67"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 58 verification

Initial review of ticket 162 (benchmark set and baseline) at commit b8c61e5 (review fixes). No human checks or gaps.

## Observations

| Plan 58-01 check | Verdict | Evidence |
| --- | --- | --- |
| BEN-001 size and spread, answer rows | Verified | I parsed 40 files. WebVTT, SRT, Whisper JSON, speaker lines and paragraphs each contributed 8. The language counts were 31 English and 3 each Spanish, French and German. I checked the nine non-English openings. The six paired meetings covered ferries, school lunches and gardens. Their decisions differed, including dawn versus sunset, lentil soup versus bean stew and tulips versus crocuses. The 60 answer rows included 15 empty lists. The README states synthetic authorship for this project. Tests at lines 101–181 of tests/test_benchmark.py compared the inventory and counts with parsed data. |
| BEN-001 hard questions, valid gold | Verified | Of 240 rows, 126 paraphrases (52.5%) had zero content-word overlap. The speaker/time union had 44 (18.33%), with 25 speaker and 19 time. All 54 cross-language rows (22.5%) had English questions and non-English evidence. The 40 multi rows (16.67%) each asked about two facts with distinct spans. Lines 182–230 checked tags, lowercased words, documented stop words, speaker names, times and spans. I counted 300 distinct IDs. Lines 28–58 validated both files against parsed meetings. The retrieval and answer validators covered EVAL-003 and EVAL-004 respectively. |
| BEN-002 headroom | Verified | The cached default run returned 0.5625 recall@5. The saved record passed the offline test at lines 269–287. Both live runs matched all five recorded metrics and each scored 240 rows with zero exclusions. |
| BEN-002 CI floors | Verified | The existing CI workflow runs pytest. Lines 62–84 and 290–312 feed fresh hash scores into both comparisons. Equality passed at 0.4466666666666667 recall@5 and 0.3715839947089947 mrr@10. Each independent drop of 0.0201 raised the expected assertion. |

## Measurements

I unset MNV_CONFIG and MNV_EMBEDDER and set HF_HUB_OFFLINE=1 and UV_OFFLINE=1. I used fresh stores and a temporary hash configuration with `models: {embed: {type: hash}}`.

```sh
uv run --no-sync mnv ingest tests/eval/bench/meetings --store "$default_store"
uv run --no-sync mnv eval retrieval --gold tests/eval/bench/retrieval-gold.jsonl --store "$default_store" --json
uv run --no-sync mnv ingest tests/eval/bench/meetings --embedder hash --store "$hash_store"
uv run --no-sync mnv --config "$hash_config" eval retrieval --gold tests/eval/bench/retrieval-gold.jsonl --store "$hash_store" --json
```

| Embedder | recall@5 | mrr@10 | ndcg@10 |
| --- | --- | --- | --- |
| model2vec | 0.5625 | 0.4705357142857143 | 0.46700266620387937 |
| hash | 0.4666666666666667 | 0.3915839947089947 | 0.37536096994189183 |

I checked the pinned snapshot against src/mnv/embeddings.py and docs/audit/baseline.json. The date was 2026-12-26. The machine matched Mac16,8, macOS 26.5.2 and arm64. Python 3.13.18, uv 0.13.8 and all six package versions matched. The record marks answer metrics as unmeasured.

The configuration hashes differed across temporary stores. The evaluator includes the store path in the serialized configuration at src/mnv/retrieval_eval.py lines 112–132 and 190–193. The execution summary lists earlier scores. The review fix and baseline reflect the final questions.

## Checks

- `uv run --no-sync pytest tests/test_benchmark.py -q` passed 20 cases in 6.61 seconds. The tests use live readers and retrieval, with ten invalid input cases and two independent regression cases. No disabled tests or writes to the expected values. The saved measurements serve as fixed references.
- `uv run --no-sync pytest -q` passed 2673 cases in 306.76 seconds. The offline configuration deselected five model cases.
- `uv run --no-sync ruff check .` passed.
- `openspec validate --all --strict` passed all 21 entries.
- `git diff --check ea97dba HEAD` passed. The classification commit marks the start of this comparison. Only the benchmark files, baseline, test and planning records changed.

## Artifacts and links

The GSD file check passed five files and reported a directory for meetings. I verified its 40 parsed transcripts directly. The link checker found the baseline path. I traced the other three paths through the BENCH constant at lines 19–40. The fixtures use read_transcript, read_gold and valid_row. The live evaluator uses GOLD and the hash fixture. The inventory reads README.md directly. All six artifacts and four links verified.

The roadmap follows the ten task groups in order across phases 58–67. Both phase 58 requirements map to plan 58-01 and the benchmark specification. No orphaned requirements. The decision gate found no trackable entries. No probe scripts or dynamic pages applied. The implementation scan found no stub or debt markers. Roadmap placeholders belong to later phases.
