# Phase 68 — Cross-language retrieval audit research

## User Constraints

Ticket 194 supplies the scope. Keep the original evidence and defer measurements to execution.

## Summary

The published results differ within reranking. The current row reports zero at five, while the disabled row reports one hit in 54. Compare the actual question IDs before inferring a common failure. [VERIFIED: docs/audit/reranking.md:42-48] `| current | cross-language | 0.000000 | 0.018519 | 0.003086 | 0.006596 |`

The multilingual row also differs between cutoffs. Inspect ranks six through ten alongside the first five. [VERIFIED: docs/audit/embeddings.md:63] `| potion-multilingual-128M | tag cross-language | 54 | 0.018519 | 0.037037 | 0.008818 | 0.015432 |`

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Evidence |
|---|---|---|---|
| Evidence alignment | Local evaluation | Transcript parsing | [VERIFIED: tests/test_benchmark.py:29-53] `assert span["last"] <= len(meetings[key].utterances)` |
| Ranking | Local adapter | Temporary index | [VERIFIED: bench/run.py:67-77] `hits = list(adapter.query(row["query"]))` |
| Decision analysis | Local comparison | JSON reports | [VERIFIED: bench/compare.py:40-43] `raise ValueError("question sets differ")` |

## Project Constraints (from AGENTS.md)

Use GSD, keep OpenSpec authoritative and cite IDs. Keep tests offline with deterministic fixtures. Preserve test coverage. Use English comments and portable paths. Limit changes to the ticket.

<phase_requirements>
## Phase Requirements

Read the benchmark delta spec, proposal and design under `openspec/changes/audit-open-alternatives/`.

| ID | Research support |
|---|---|
| BEN-001 | Parsed transcript fixtures |
| BEN-003 | Runner and scorer trace |
| BEN-004 | Area commands and candidate identities |
| BEN-005 | Paired comparison and design D4 |
</phase_requirements>

## Standard Stack

Keep the locked environment. [VERIFIED: pyproject.toml:6-15] `requires-python = ">=3.11"`, `"model2vec==0.12.1"`, `"numpy>=2.4.6"`. Use the audited versions from each area document. No new package selection.

## Architecture Patterns

Gold and parsed meetings → adapter index → ranked spans → per-question scores → tag and overall aggregates → paired comparison.

Start with a known positive and a negative control. Trace the exact meeting identifier and inclusive boundaries. [VERIFIED: src/mnv/retrieval_eval.py:78-82] `if index in credited or meeting != item["meeting_id"]:` and `if first <= item["last"] and item["first"] <= last:`

## Don't Hand-Roll

Reuse the paired comparison. [VERIFIED: bench/compare.py:28-31] `rng = np.random.default_rng(0)` and `samples = np.empty(10_000)`.

## Common Pitfalls

An in-bounds span can still point to the wrong utterance. Inspect the actual text. Check candidate generation before attributing a miss to reranking. Keep the full question set for paired comparisons. [VERIFIED: bench/run.py:87-89] `for tag in set(row.get("tags", [])):` and `overall, excluded = aggregate([row["metrics"] for row in rows])`.

## Validation Architecture

### Test Framework

Use pytest with the project defaults. [VERIFIED: pyproject.toml:30-47] `"pytest>=8"` and `addopts = "-m 'not model'"`.

### Phase Requirements → Test Map

| ID | Check | Command | Status |
|---|---|---|---|
| BEN-001 | Gold bounds | `uv run pytest tests/test_benchmark.py::test_valid_gold` | Existing |
| BEN-003 | Span scoring | `uv run pytest tests/test_retrieval_eval.py` | Existing |
| BEN-004 | Cached measurements | Area commands | Manual CPU |
| BEN-005 | Paired outputs | Area comparison commands | Manual review |

### Sampling Rate

Run the targeted regression before and after any correction. Finish with `uv run pytest`, `uv run ruff check .` and `openspec validate --all --strict`.

### Wave 0 Gaps

Select the regression location after isolating the first divergence. Preserve the failing assertion and its observed output. If the data supports a model limitation, record the evidence.

## Security Domain

Local input validation applies. Keep adapter identifiers constrained and use repository files only. [VERIFIED: bench/run.py:28-34] `if path.resolve() != path or not path.is_file():`

## Environment Availability

Version probes found uv 0.13.8, OpenSpec 1.16.0 and Python 3.15.2. Verify the project interpreter, cached packages and pinned snapshots before execution.

## Sources

The benchmark delta, area documents, runner, scorer and comparison code cited above provide the planning evidence. The cause remains open pending execution.
