# Phase 67 — Decision report research

**Researched** 2026-12-27
**Domain** Offline benchmark comparison
**Confidence** High for input coverage and comparator behavior

## Sources and scope

The [decision rule](../../../openspec/changes/audit-open-alternatives/design.md#d4-a-number-not-an-opinion) and [report specification](../../../openspec/changes/audit-open-alternatives/specs/benchmark/spec.md#requirement-ben-005-decision-report) govern the analysis. The checkout matches origin/main for the audit documents and result files. The eight documents include separate readers and packaging audits.

## Evidence inventory

| Audit | Candidate records alongside current.json |
|---|---|
| [Chunking](../../../docs/audit/chunking.md) | fixed, sentence, semantic |
| [Embeddings](../../../docs/audit/embeddings.md) | potion_base_32m, potion_retrieval_32m, potion_multilingual_128m |
| [Store](../../../docs/audit/store.md) | faiss, lancedb, usearch |
| [Lexical fusion](../../../docs/audit/lexical-fusion.md) | bm25s, convex, fts5, tantivy |
| [Reranking](../../../docs/audit/reranking.md) | l2, l4, l6, off |
| [Metrics](../../../docs/audit/metrics.md) | measures, rx, trec |
| [Readers](../../../docs/audit/readers.md) | pysrt, srt, webvtt |
| [Packaging](../../../docs/audit/packaging.md) | pex, pipx, uv_tool |

## Comparison method

The [comparator](../../../bench/compare.py) joins questions by ID and formats gains to six decimal places and relative costs to two. Its bootstrap function returns unrounded values. The 26 pairs use the baseline in each area. Manifests, parsing timings, fixture checks and installation records have different schemas.

## Interpretation

The embedding rerun includes dependency startup for all models. The chunking replay reversed the initial build advantage. Lexical tuning selected weight zero. The optional classify path uses a similarity proxy and off serves as the control.

The comparator reports undefined relative changes for zero baseline extra bytes. Packaging records installed bytes separately by host. Reader fixture accuracy measures parsing. The reranking audit identifies missing cached models and unmeasured child memory.

## Validation

The existing Python comparator and offline suite cover the execution workflow. The [validation map](67-VALIDATION.md) identifies the manual checks for evidence and decisions. Research used source inspection only.
