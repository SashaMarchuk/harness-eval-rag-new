---
phase: 60-chunking-audit
verified: 2026-12-26T13:41:36Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/60-chunking-audit/60-01-PLAN.md",".planning/phases/60-chunking-audit/60-01-SUMMARY.md","bench/candidates/chunking/current.py","bench/candidates/chunking/fixed.py","bench/candidates/chunking/semantic.py","bench/candidates/chunking/sentence.py","bench/chunking_common.py","bench/compare.py","bench/results/chunking/current.json","bench/results/chunking/fixed.json","bench/results/chunking/semantic.json","bench/results/chunking/sentence.json","bench/run.py","bench/test_chunking_audit.py","docs/audit/chunking.md","src/mnv/layers.py"]
covered_digest: "v4:sha256:9b7b3d2911afc8dba983afcfbcda386b227ca85ac867d621ce8577c99c6e0a8c"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 60 chunking audit verification

Initial verification of the chunking audit in plan 60-01. I checked the benchmark specification, design and task group 3 under `openspec/changes/audit-open-alternatives/`. No previous verification, overrides, deferred human checks, probes or phase context decisions were present.

## Observable truths and requirements coverage

| Check | Verdict | Evidence |
|---|---|---|
| BEN-004 area audit and BEN-001 benchmark set | VERIFIED | The audit names the MIT-licensed mini-mnv 0.1.0, semchunk 4.1.1, pySBD 0.3.4 and Chonkie 1.7.0 with source links. Its setup records the Mac16,8 CPU, date, versions, pinned model and commands. Each committed file has 240 unique IDs matching the synthetic gold file. |
| BEN-003 reported numbers and design D5 | VERIFIED | I compared all 24 quality rows and four cost rows with the JSON values at the displayed precision. All matched. Each report contains all four scores for every question, overall and across five tags, with zero exclusions. All six resource measurements exist. The audit explains the undefined relative install change with a zero reference. |
| BEN-003 paired comparison and design D4 | VERIFIED | All three comparison outputs matched the audit verbatim twice. Fixed and semantic tie on the lower bound at zero. Fixed wins on build time. See the decision below. |
| Design D3 and D5 safeguards | VERIFIED | The branch diff from classification commit 64a2b93 covers planning, benchmark files and the audit. Production code, project dependencies, lockfile and CI have no changes. Tests use hash or mocks. The semantic adapter requests local files only. |

## Artifacts and wiring

GSD `verify.artifacts` passed all nine paths. The four adapters in `bench/candidates/chunking/` feed four committed files in `bench/results/chunking/`. The audit at `docs/audit/chunking.md` references those files in its comparison commands.

GSD `verify.key-links` found the direct comparison link. I verified the two indirect links through source and execution.

| Link | Evidence |
|---|---|
| Runner to current | `bench/run.py` lines 23–52 resolve the candidate path dynamically. Lines 67–73 call build and query. The current adapter exports the embeddings reference adapter, which ingests meetings and maps search hits to utterances. The reference test passed. |
| Semantic to layers | Semantic inherits `Alternative` from `bench/chunking_common.py`. Its build temporarily patches `mnv.layers.build_windows`, called by `src/mnv/layers.py` line 187. The restoration test passed for every alternative after simulated ingest failure. |
| Results to audit | The runner scores search hits against gold rows, aggregates tags and measures process and index costs. The comparison script pairs rows by ID. I checked its printed output against each saved block. |

The fixed adapter uses semchunk offsets. The sentence adapter uses pySBD spans. The semantic adapter uses Chonkie with the project embedder. The shared code restores speaker labels, maps utterance positions and handles overflow. The empty return handles empty input. No unresolved debt markers or disabled audit tests surfaced. The reference test checks consistency. The boundary tests independently check expected text, coverage and token limits.

## Behavioral checks

I captured the sentence command's standard output in memory to preserve the committed result.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --offline --with pysbd==0.3.4 python bench/run.py --area chunking --candidate sentence --set tests/eval/bench --json
```

The decoded reports matched exactly after removing only the costs object. This includes all 240 question IDs, per-question scores, exclusions, overall and tag scores.

| Sentence run | Build (s) | Median (ms) | P95 (ms) | Peak memory (bytes) | Index (bytes) | Extras (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| Committed | 1.0932 | 100.3100 | 187.8673 | 278216704 | 3420160 | 198199 |
| Verification | 1.2083 | 99.9780 | 138.5358 | 288178176 | 3420160 | 198199 |

Both sizes matched. Timing and peak memory varied.

## Decision

I ran `uv run --offline python bench/compare.py bench/results/chunking/current.json bench/results/chunking/<candidate>.json` twice for each candidate. The script uses 10,000 paired resamples with seed 0.

| Candidate | Recall@5 gain interval | Build change | Query P95 change | Peak memory change | Verdict |
|---|---|---:|---:|---:|---|
| Fixed | [0, 0] | −76.32% | +11.40% | −1.67% | Cost winner |
| Sentence | [−0.108333, −0.016667] | −74.20% | +77.78% | −2.39% | Ineligible |
| Semantic | [0, 0] | −69.85% | +50.53% | +7.82% | Qualifies on cost |

No lower bound exceeds zero. Fixed and semantic clear −0.02 and reduce build time by more than 30%. Fixed has the larger reduction. Sentence misses the lower bound. The recommendation follows the committed runs. The audit reports that the build advantage reversed on repeat runs, so its stability remains uncertain.

## Checks

- `uv run --offline pytest -q bench/test_chunking_audit.py -k test_reference` passed one case.
- `uv run --offline pytest -q bench/test_chunking_audit.py -k test_restore_and_missing` passed three cases.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline pytest bench/test_chunking_audit.py -x` passed all eight cases. The plan uses the earlier filename. The renamed file runs separately because pytest defaults to `tests/`.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 23 items.
- `HF_HUB_OFFLINE=1 uv run --offline pytest -q` passed 2673 tests in 421.78 seconds. The default configuration deselected five model tests.

All four checks passed. No gaps or human verification items remain.

_Verifier: gsd-verifier_
