---
phase: "22"
slug: utterances-and-topic-segments
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 22 validation

Use the scenario anchors below for the expected values. All checks are planned. Record results during execution.

## Test infrastructure

Use pytest with the project's `pyproject.toml` and offline fixture in `tests/conftest.py`. The paths below are proposed new test files. Keep the end-to-end checks on the public layer builder, with real readers and explicit backends. Use synthetic vectors or scores to isolate numerical cases. Choose test expectations independently of the production code.

## Scenario and evidence map

| Source | Planned check | Execution |
|---|---|---|
| [LAY-001, weekly sync](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-the-weekly-sync-utterances) | Read the sample, check the first and last records, positions and links, then compare vectors with separately embedded transcript text. | Offline integration |
| [LAY-001, filtering](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-empty-utterances-are-skipped) | Construct a transcript with blank text between two retained rows and inspect numbering and text/vector alignment. Include a nonblank stop-word row. | Offline unit |
| [LAY-002, fields](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-segment-fields) | Use repeated speakers and distinct timestamps. Check metadata, membership, parent links and joined-text embeddings independently of the builder. | Offline integration |
| [LAY-002, short](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-short-meetings-are-not-split) | Exercise one and five retained rows, including an apparent topic change. | Offline unit |
| [LAY-002, similarity](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-gap-similarity) | Compare every gap of a small array to hand-calculated scores. Include edge windows, cancellation and a zero vector. | Offline unit |
| [LAY-002, boundaries](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-boundaries) | Use explicit scores to distinguish population from sample deviation, a cutoff equality, competing cuts of different rank and equally ranked competing cuts. | Offline unit |
| [LAY-002, forced splitting](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-long-segments-are-split) | Exercise 12 and 13 identical-text rows, then 16 identical rows for repeated splitting. With equal scores the last fixture should yield lengths 3, 3 and 10. Add distinct internal scores to distinguish the best legal cut from the first legal cut. | Offline unit |
| [LAY-002, coverage](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-segments-cover-the-meeting) | Parameterize over the sample TXT and VTT files. Flatten memberships, compare the full ordered list with source-derived expectations, then check the reverse links. | Offline integration |
| [LAY-002, weekly hash](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-the-weekly-sync-splits-into-three-topics-hash-embedder) and [retro](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-the-incident-retro-is-one-segment) | Check both sample outputs against their literal scenario expectations. | Offline integration |
| [LAY-002, weekly real model](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-the-weekly-sync-splits-at-the-billing-and-hiring-topics-real-model) | Run the same public operation with the actual pinned model. Compare segment count and starts with the scenario. | Explicit `model` test |

## Sampling and execution gates

### Task mapping

| Task in 22-01-PLAN.md | Scenario rows above | Focused command |
|---|---|---|
| 22-01-01 | LAY-001 filtering, LAY-002 fields and short | `uv run pytest -q tests/test_layers.py` |
| 22-01-02 | LAY-001 weekly sync, LAY-002 similarity, boundaries, coverage, weekly hash and retro | `uv run pytest -q tests/test_layers.py` |
| 22-01-03 | LAY-002 forced splitting and weekly real model | `uv run pytest -q tests/test_layers.py` and `uv run pytest -m model -q tests/test_layers_model.py` |

### Run schedule

| When | Command | Evidence to retain |
|---|---|---|
| At the first task for each behavior | Add the applicable failing tests to `tests/test_layers.py` or `tests/test_layers_model.py`, then run the focused command. | Assertion or collection failure followed by passing assertions after implementation |
| After each offline task | `uv run pytest -q tests/test_layers.py` | Passing numerical or fixture checks for the completed work |
| After each wave | `uv run ruff check .` and `uv run pytest` | Clean lint and default suite using the hash fixture |
| Once both test modules exist | `uv run pytest --collect-only -q tests/test_layers.py tests/test_layers_model.py` and `uv run pytest -m model --collect-only -q tests/test_layers.py tests/test_layers_model.py` | Confirm the real-model node appears only in the second selection. |
| Before phase verification | `uv run pytest -m model` with the pinned snapshot available | Record the actual result for the PR, including the real weekly-sync assertion. |

## Wave 0 gaps and sign-off

The existing harness supplies pytest, backend isolation and marker selection. Introduce the focused tests with the work they exercise. No additional test framework or CI service is needed.

- [ ] The fixture and synthetic checks cover both linked requirements, including all listed scenarios.
- [ ] Each implementation task has a focused passing command recorded.
- [ ] Ruff and the full default suite pass.
- [ ] The marked suite executes successfully with the actual pinned model.
