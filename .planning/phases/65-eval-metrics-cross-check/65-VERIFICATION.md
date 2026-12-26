---
phase: 65-eval-metrics-cross-check
verified: 2026-12-26T13:28:34Z
status: gaps_found
score: 5/5 must-haves verified
covered_files: [".planning/phases/65-eval-metrics-cross-check/65-01-PLAN.md",".planning/phases/65-eval-metrics-cross-check/65-01-SUMMARY.md","bench/candidates/embeddings/current.py","bench/candidates/metrics/current.py","bench/candidates/metrics/measures.py","bench/candidates/metrics/projection.py","bench/candidates/metrics/rx.py","bench/candidates/metrics/trec.py","bench/compare.py","bench/results/metrics/current.json","bench/results/metrics/measures.json","bench/results/metrics/rx.json","bench/results/metrics/trec.json","bench/run.py","bench/test_metrics.py","bench/test_run.py","docs/audit/metrics.md","src/mnv/retrieval_eval.py"]
covered_digest: "v4:sha256:3a4aa517bd2c07832e63f5192c2d3b934765cc6341d7bdbd933b3bb110b0de35"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Plan link to bench/candidates/metrics/ranx.py"
    status: partial
    reason: "The plan names ranx.py. The runner loads rx.py for ranx."
    artifacts:
      - path: bench/candidates/metrics/rx.py
        issue: "The filename differs from the plan link."
    missing:
      - "A plan link naming the actual adapter."
---

# Phase 65 verification

The retrieval metrics audit supports keeping the current scorer. The plan has one stale filename. This affects the literal link check only.

## Observable results

| Reference | Status | Evidence |
| --- | --- | --- |
| BEN-001 and BEN-004, inputs and provenance | Verified | All four reports matched the 240 unique gold IDs and each ordered input fingerprint. The audit lists the four releases, sources, licenses and commands. The operator approved all three pins in ticket 159, comment 7. The audit records the shared backend and package flags. |
| BEN-003, measurements | Verified | I recomputed all four means from each report for the full set and each of five tags. All 96 displayed values matched. All exclusions were zero. All 24 cost cells matched their JSON values. The runner times each query before scoring. |
| BEN-004, metrics | Verified | A fresh hash ingest and retrieval CLI matched the four current aggregates and every row exactly. All alternatives matched both recalls and reciprocal rank to four decimals. Each differed on the same 31 nDCG rows listed in the audit. Each has two unit ranges. Multiplying the current score by 1 + 1/log₂(3) reproduced each library score within 10⁻¹². |
| BEN-003 and D4, decision | Verified | Every recall@5 pair had zero difference. Every bootstrap draw therefore has zero gain. The three comparison outputs matched the audit verbatim. The largest eligible reduction was 10.8831% in peak resident memory for trec. The extra package baseline was zero. No candidate qualified. |
| D5, replay | Verified | The trec command reproduced all fields except the four process measurements below. The audit records the date, platform, versions and reasons for omitting real-model costs and transitive package sizes. |

## Artifact and link checks

The GSD artifact command accepts files only. It flagged both directory entries. Manual inspection confirmed five substantive Python modules and four tracked JSON reports. The audit passed the file check. Each JSON report supplied the displayed scores and costs.

The runner resolves the candidate name at runtime in `bench/run.py` and calls the selected scorer. The current adapter imports the shared retrieval path. The three library adapters inherit that path and apply `projection.py` to the same ranked spans. The projection merges ranges at one rank. The current scorer in `src/mnv/retrieval_eval.py` counts each range separately in the ideal ranking.

The GSD link checker confirmed the audit reference to current.json. Its second check failed on the literal ranx.py path. The audit command selects rx.py, which imports ranx and calls ranx.evaluate. The other library filenames are trec.py and measures.py. The ticket specifies the adapter directory.

## Runtime evidence

- `mnv ingest tests/eval/bench/meetings --embedder hash --store <temporary index>` followed by `mnv eval retrieval --gold tests/eval/bench/retrieval-gold.jsonl --store <temporary index> --json` matched all 240 rows.
- `MNV_EMBEDDER=hash uv run --with pytrec-eval-terrier==0.5.11 python bench/run.py --area metrics --candidate trec --set tests/eval/bench --json` ran offline with stdout captured in memory. The index was 3,420,160 bytes and the extra packages were 465,498 bytes. The replay measured 1.2373 seconds to build, 18.9033 ms median, 37.6804 ms p95 and 132,956,160 bytes peak memory.
- `uv run python bench/compare.py bench/results/metrics/current.json bench/results/metrics/<candidate>.json` ran twice each for rx, trec and measures. All six outputs matched the corresponding audit blocks. The implementation uses 10,000 resamples with seed 0.
- `uv run pytest bench/test_metrics.py::test_scoring_and_fingerprints -q` passed. The worker also confirmed all three metrics tests passed.
- `uv run ruff check .` passed. `openspec validate --all --strict` passed all 23 checks.
- `MNV_EMBEDDER=hash UV_OFFLINE=1 uv run pytest` passed all 2,673 offline tests in 365.07 seconds. The default selection excluded five model tests.

## Scope and review

The metrics portion of BEN-004 is verified. The other areas have separate phases. The diff from the planning revision shows zero changes to the manifest, lockfile and production package. All benchmark commands use the local hash embedder. The default tests use offline fixtures. The scan found no unresolved debt markers or empty production implementations. The empty hit list in the test exercises a judged miss. No shell probes or deferred human checks were declared.

_Verifier: gsd-verifier_
