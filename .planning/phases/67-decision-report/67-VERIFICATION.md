---
phase: 67-decision-report
verified: 2026-12-26T18:47:00Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/67-decision-report/67-01-PLAN.md",".planning/phases/67-decision-report/67-01-SUMMARY.md","docs/audit/REPORT.md"]
covered_digest: "v4:sha256:3e27af5c3a1fbd4587ce9fd26ca897bfeb284cf4e4a88185345a42fbe04dfca6"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 67: Decision report verification

The decision report passed initial verification. The phase plan and roadmap both map to BEN-005 (decision report). I checked the canonical specification and design, including D4 (decision rule), against the committed inputs.

## Goal achievement

| Check | Status | Evidence |
| --- | --- | --- |
| BEN-004 (area audits) and BEN-005 | VERIFIED | `docs/audit/REPORT.md:9-16` contains eight distinct rows. Each links to its tracked audit. The 26 candidate entries match 26 unique commands. |
| BEN-005, Rule applied | VERIFIED | All 26 commands returned zero. Every gain, interval, build, query p95 and peak memory percentage matched. All six installation changes matched. See the replay below. |
| BEN-005, replacement work | VERIFIED | Lines 20–22 cover three replacements. Each identifies dependency work, store handling and documentation. |

## Replay

I ran the literal commands in the report from the repository root using Python subprocess argument lists. I checked each command against the expected area and candidate paths before execution. Each pair used its own `current.json` and 240 matching question IDs. I independently applied D4 to the full precision bootstrap results and cost ratios. The comparator uses 10,000 paired resamples and seed 0. The `extra_bytes` change was undefined in all 26 comparisons.

| Area | Result | Evidence |
| --- | --- | --- |
| Store | Keep DuckDB | Faiss, LanceDB and USearch had zero gain intervals. USearch had the largest saving, 13.71% on query p95. |
| Chunking | Fixed with semchunk | Fixed and semantic each had interval [0, 0]. Build time fell 76.32% and 69.85% respectively. Fixed also had the smaller query p95 increase. Sentence had lower bound -0.108333. The audit confirms the reversed timing on replay. |
| Embeddings | Keep potion-base-8M | Corrected base 32M had lower bound -0.012500. Build, query p95 and memory rose 14.05%, 140.37% and 114.85%. Retrieval 32M and multilingual 128M had lower bounds -0.029167 and -0.054167. |
| Lexical fusion | Convex | Lower bound +0.066667. BM25S, FTS5 and Tantivy had lower bounds -0.029167, -0.029167 and -0.033333. |
| Reranking | MiniLM L6 | Lower bound +0.012500. L2, L4 and off had lower bounds -0.116667, -0.020833 and -0.150000. |
| Metrics | Keep current scorer | All three intervals were [0, 0]. The largest saving was 10.88% on trec peak memory. |
| Readers | Keep current readers | All three intervals were [0, 0]. The largest saving was 2.02% on pysrt peak memory. |
| Packaging | Keep uv sync | All three intervals were [0, 0]. The largest saving was 10.48% on macOS installed size with uv_tool. |

I divided each candidate's `installed_bytes` by its host baseline and subtracted one. The eight tracked installation records give these percentages.

| Candidate | Darwin arm64 | Linux aarch64 |
| --- | --- | --- |
| pex | +50.06% | +46.38% |
| pipx | +0.87% | +0.62% |
| uv_tool | -10.48% | -8.83% |

## Follow-up evidence

- Chunking specifies semchunk 4.1.1, rebuilding windows, embeddings and indexes from transcripts, and documenting splits, citations and rebuild steps.
- Lexical fusion uses existing dependencies and stored vectors. It calls for refreshing cached search data and documenting the zero lexical weight, loading, memory and ranking.
- Reranking specifies the pinned checkpoint and optional torch and transformers versions. It explains why stores need no migration and lists setup, activation and cost documentation.

The report identifies unmeasured results and explains the measurement limits. I checked the reader fixtures, metric discrepancy, corrected embedding startup, optional classify proxy, candidate loading and chunking timing against the audits.

## Artifacts and links

GSD artifact verification passed 1/1. Link verification passed 2/2. The report links to D4 and invokes `bench/compare.py` on tracked files under `bench/results/`. The replay confirmed the data flow. The audit inputs matched origin/main. The report was the only deliverable outside planning files. The phase diff showed no replacement code or dependency changes. No fresh benchmark ran. The report contained no debt markers or placeholders.

## Repository checks

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline pytest` | 2,682 passed, 5 model tests deselected, 311.02 seconds |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | Exit 0 |
| `git diff --check HEAD -- docs/audit/REPORT.md` | Exit 0 |

No unresolved checks or human decisions remain. The two review prompts in the plan are covered by the replay and audit checks above.

_Verifier: gsd-verifier_
