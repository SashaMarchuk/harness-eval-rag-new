# Phase 22 research · Utterances and topic segments

Researched 2026-12-09 for ticket #45. Confidence is high for the existing Python interfaces and test harness. The implementation structure below is a recommendation.

## User Constraints

Use the phase 22 mapping, “LAY-001, LAY-002,” and the linked scenarios as the acceptance source. [VERIFIED: .planning/ROADMAP.md:85-91]

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
</canonical_refs>

## Summary

Build one in-memory operation taking a meeting ID, a parsed transcript and a Phase 21 embedder. Compute boundaries before constructing the returned records so both directions of each parent link are complete. Keep the numerical helpers independently testable with small arrays. Design D5 supplies the algorithm and identifies the untested forced-split path. [CITED: openspec/changes/add-layered-embeddings/design.md#d5-segmentation-embedding-similarity-breakpoints-own-code]

## Architectural Responsibility Map

| Capability | Owner | Handoff |
|---|---|---|
| Read transcript and determine meeting ID | Existing parser and caller | Pass the transcript and filename stem into the layer builder. The index already passes `transcript.utterances, path.stem`. [VERIFIED: src/mnv/index.py:168-175] |
| Embed ordered texts | Existing Phase 21 backend | Inject the object exposing `def embed(self, texts: list[str]) -> np.ndarray:`. [VERIFIED: src/mnv/embeddings.py:25-37,69-74] |
| Score gaps, choose boundaries, construct records | Proposed in-memory Python module | Return ordered utterance and segment records to the caller. |

<phase_requirements>

## Phase Requirements

| OpenSpec reference | Planning support |
|---|---|
| [LAY-001](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#requirement-lay-001-utterance-layer) | Reader adapter, embedding input and linked-record checks |
| [LAY-002](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#requirement-lay-002-topic-segment-layer) | Numerical helpers, partition checks and both backend fixtures |

</phase_requirements>

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-10]
- Keep local deterministic operation, the pinned model, hash-based offline tests and the opt-in real model convention. Include tests with every change and retain existing test strength. Work only on the ticket. Write English comments and PRs. Apply PRC-001 media rules for changes to a user-visible page or serving module. [CITED: AGENTS.md#rules]
- Read the delta before planning, execution and verification. Keep behavioral requirement text in OpenSpec, preserve its IDs and use canonical references in phase planning. GSD owns implementation, treats OpenSpec as read-only and leaves archiving until after the milestone PR merges. Use the repository's delta-to-ID procedure at milestone creation. [CITED: AGENTS.md#requirements-openspec--gsd]

## Standard Stack

Use existing dependencies. The manifest declares `requires-python = ">=3.11"`, `"numpy>=2.4.6"`, `"model2vec==0.12.1"` and `"pytest>=8"`. No additional installation is proposed for the phase. [VERIFIED: pyproject.toml:5-11,17-22]

## Architecture Patterns

```text
Transcript + meeting ID → filter rows → embed ordered text batch
                                      → score gaps → choose contiguous slices
                                      → join each slice's text → embed segment batch
                                      → return both record lists with parent links
```

Use half-open slices internally, with boundaries in the coordinate system of the filtered rows. Compare a proposed cut against its two currently adjacent boundaries. Keep scores indexed by their original gaps through the forced-split pass. Build slices in chronological order once cuts are final. [CITED: openspec/changes/add-layered-embeddings/specs/layers/spec.md#requirement-lay-002-topic-segment-layer]

## Don't Hand-Roll

Reuse both transcript readers through `read_transcript`. The existing tests exercise the same shape from both formats. Reuse the embedder's ordered batch API and the existing speaker-order idiom `list(dict.fromkeys(u.speaker for u in group))`. The word-budget chunker belongs to the BM25 index. [VERIFIED: tests/test_ingest_read_transcript.py:12-19,29-43; src/mnv/chunking.py:34-45,62-69; src/mnv/embeddings.py:25-37,69-74]

## Common Pitfalls

- Testing the whitespace case only through a file reader can hide a missing layer filter because both parsers already discard blank bodies. Construct a transcript directly for that test. [VERIFIED: src/mnv/ingest.py:37-48,112-119]
- Design D5 identifies a coverage gap for forced splitting. Use a constant-score fixture long enough to require a second split. Use different synthetic scores to check that score rank takes priority over gap position. [CITED: openspec/changes/add-layered-embeddings/design.md#d5-segmentation-embedding-similarity-breakpoints-own-code]
- Keep a text-bearing row whose embedding is zero. In the hash backend a row can stay zero even with nonblank input. Include a fixture with canceling vectors to exercise zero window means. [VERIFIED: src/mnv/embeddings.py:11-22,29-37]

## Code Examples

The existing backend contract is exercised directly by the real-model test. [VERIFIED: tests/test_embeddings_model.py:7-14]

```python
backend = get_embedder("model2vec", local_files_only=True)
```

Use that setup in the opt-in segmentation test. In default integration tests inject the hash backend. For the numerical tests, use hand-calculated expectations independent of the production helpers.

## Validation Architecture

Use the [phase validation matrix](22-VALIDATION.md) for scenario-level coverage, commands and execution gates. Include fixture-level assertions on record fields and embedding values, numerical unit tests, offline corpus traversal, and the opt-in real-model sample. Existing pytest configuration sets `addopts = "-m 'not model'"`. [VERIFIED: pyproject.toml:31-34]

## Security Domain

Keep the layer builder a local data transformation. Pass text as data to the existing embedder. Use the fixture that sets `"MNV_EMBEDDER", "hash"` and `"HF_HUB_OFFLINE", "1"` for ordinary tests. Authentication, sessions, authorization and application cryptography have no entry point in the proposed module. [VERIFIED: tests/conftest.py:4-8]

## Environment Availability

The planning host reports `uv 0.13.8`. The pinned snapshot directory and its model, tokenizer and configuration entries are visible in the local Hugging Face cache. Runtime model loading and the phase assertions remain execution checks. [VERIFIED: local uv --version and snapshot directory inspection, 2026-12-09]

## Assumptions Log

The all-blank input case has no first or last retained row from which to construct a segment. Use empty result lists for this edge and identify it as an implementation convention. [ASSUMED]
