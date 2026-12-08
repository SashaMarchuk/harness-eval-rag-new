# Phase 23 meeting layer research

## User Constraints

Use the OpenSpec sources below for all product decisions. The phase scope is `**Requirements**: LAY-003`. [VERIFIED: .planning/ROADMAP.md:108-114]

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
</canonical_refs>

<phase_requirements>

| ID | Canonical description and scenarios | Research support |
|---|---|---|
| LAY-003 | [Meeting layer](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#requirement-lay-003-meeting-layer) | Builder composition, chronological ordering, date parsing and independent fixture oracles below |

</phase_requirements>

## Summary

Add a three-layer entry point in the layer module. Have it call the existing builder once, then construct the meeting from the returned records and the original title. This preserves two-value unpacking by existing callers, including the marked model test. The current return statement is `return items, segments` and the marked test uses `_, segments = build_layers(path.stem, read_transcript(path), backend)`. [VERIFIED: src/mnv/layers.py:103-117] [VERIFIED: tests/test_layers_model.py:10-15]

## Architectural Responsibility Map

| Capability | Owner | Input and output |
|---|---|---|
| Extractive selection and metadata | Local Python layer builder | Ordered utterances and segments plus title → meeting fields. See design D1 and D6. [CITED: openspec/changes/add-layered-embeddings/design.md#d6-summary-extractive-centroid-based] |
| Meeting vector | Injected embedding backend | One batch containing the finished meeting text → first result row. Both backends expose `def embed(self, texts: list[str]) -> np.ndarray:`. [VERIFIED: src/mnv/embeddings.py:25-37] [VERIFIED: src/mnv/embeddings.py:69-74] |

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Cover changes with tests, preserving existing assertions. Use offline hash tests by default and the pinned local model for real use. Keep work limited to the ticket, use English for code comments and PRs, and attach visual evidence to page-changing PRs. [VERIFIED: AGENTS.md:7-17]
- Keep requirement prose in OpenSpec. Read the linked specs, retain IDs and canonical references, and implement through GSD. At milestone creation use the delta IDs and titles without interviewing. Archive the change after its milestone PR merges. [VERIFIED: AGENTS.md:19-24]

## Standard Stack

Use existing frozen dataclasses, NumPy arrays, pytest and Python's standard date parser. The project declares `requires-python = ">=3.11"`, `"numpy>=2.4.6"` and `"pytest>=8"`. No dependency change is proposed. [VERIFIED: pyproject.toml:5-12] [VERIFIED: pyproject.toml:17-22] [VERIFIED: src/mnv/layers.py:13-35]

## Architecture Patterns

- Start with the builder's output order. Its stable timestamp sort precedes vector generation, while utterance positions are assigned during enumeration before sorting. Use the index within the returned list for tie-breaking and final presentation. [VERIFIED: src/mnv/layers.py:72-85]
- Add a meeting dataclass alongside the lower records and use the existing ordered-speaker idiom `list(dict.fromkeys(u.speaker for u in members))`. Collect segment IDs directly from the completed segments. [VERIFIED: src/mnv/layers.py:103-115]

## Don't Hand-Roll

Reuse the lower records' embeddings and the injected backend. Delegate calendar validation to the standard date parser after checking prefix syntax. Reuse transcript readers for fixture tests. TXT returns `Transcript(title, utterances)`, and VTT returns `Transcript(None, utterances)`. [VERIFIED: src/mnv/ingest.py:31-48] [VERIFIED: src/mnv/ingest.py:83-97]

## Common Pitfalls

- Guard the centroid norm before division. Stop words can produce an all-zero hash vector because accumulation occurs only under `if token not in STOP_WORDS:`. Test a four-way tie with distinct texts. [VERIFIED: src/mnv/embeddings.py:29-37]
- Validate a fixed-width ASCII calendar prefix before parsing. The local Python probe accepted both `20261103` and `2026-W46-2` with `date.fromisoformat`. Include those forms alongside impossible dates in tests. [VERIFIED: local Python 3.15.2 date.fromisoformat probe]
- Preserve the empty-input behavior in the composed entry point. The builder raises before the first embedding call, and a regression test uses `backend.embed.assert_not_called()`. [VERIFIED: src/mnv/layers.py:76-82] [VERIFIED: tests/test_layers.py:52-58]

## Code Examples

Suggested selection once scores correspond to chronological indices. The two sorts keep score order and presentation order independent. [CITED: openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-summary-rule]

```python
ranked = sorted(range(len(scores)), key=lambda index: (-scores[index], index))
return " ".join(items[index].text for index in sorted(ranked[:3]))
```

## Validation Architecture

Use the project pytest harness, `addopts = "-m 'not model'"`, and the fixture setting `MNV_EMBEDDER` and `HF_HUB_OFFLINE`. Use both real sample readers and constructed transcripts with independently specified expected results. Add meeting-layer cases to a focused test module, then run existing layer tests and the full offline suite. The companion validation file maps scenarios to commands. [VERIFIED: pyproject.toml:31-34] [VERIFIED: tests/conftest.py:4-8]

## Security Domain

The in-process layer builder receives parsed data and an explicit backend. Apply input validation to the bounded date prefix, retain the existing empty-input failure, and exercise malformed identifiers locally. There is no proposed authentication, session, authorization, cryptography or service-boundary change. [VERIFIED: src/mnv/layers.py:72-85]
