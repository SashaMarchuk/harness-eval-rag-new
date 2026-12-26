# Phase 61 — Embedding audit research

<user_constraints>
## User Constraints (from CONTEXT.md)

## Implementation Decisions

### Reproduction

- **D-01:** Compare scores by question ID and check overall and tagged scores against the committed run. Record fresh costs and explain variation. Source for the match criterion is the operator's rerun guidance. See BEN-003 (benchmark runner), BEN-004 (area audits), design D5 and `bench/run.py` (live timings and peak memory).
- **D-02:** Use the current adapter with `MNV_EMBEDDER=model2vec` and `--set tests/eval/bench` for the pinned baseline. See BEN-001 (benchmark set), BEN-002 (recorded baseline), the working brief and `bench/candidates/embeddings/current.py`.

### Recommendation

- **D-03:** Apply design D4 first. List every qualifier. Rank by highest lower confidence bound for recall@5 gain, then largest qualifying relative cost reduction, then candidate name. Name the first and state the tie-break. Keep the baseline if none qualify. Source for ordering is the operator's ranking guidance. See BEN-003, BEN-004 and BEN-005 (decision report).
- **D-04:** Treat undefined cost changes as unavailable evidence. The current adapter declares no extra packages and `bench/compare.py` prints undefined for a zero baseline. See BEN-003 and design D4.

### Planner discretion

- Choose eligible candidates from the examples or other suitable models under the pickup assumptions. Check licenses and pinned cached weights before measurement. See BEN-004 and design D3–D5.

## Deferred Ideas

Replacement work follows the audit under design D3.
</user_constraints>

<phase_requirements>
## Phase Requirements

BEN-004 (Area audits), group 4. See the canonical references in 61-CONTEXT.md.
</phase_requirements>

## Summary

Use three static model candidates with the existing loader. Confirm the licenses at the exact revisions and check cache availability before measurement. [VERIFIED: pyproject.toml:14] `"model2vec==0.12.1"`

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Encoding | Local adapter | Cached model | Isolate the variable under test |
| Index and search | Existing Python pipeline | DuckDB | Preserve ranking and span semantics |
| Analysis | Runner and comparator | Audit document | Trace each decision to saved scores |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep the work within the ticket. Use English comments and relative paths. Add offline tests without weakening coverage. Use the prescribed uv commands. Avoid package changes, production changes and weight downloads in tests or CI. The media rule applies to page changes.

## Standard Stack

Use the pinned project library. The publisher cards list MIT for the [baseline](https://huggingface.co/minishlab/potion-base-8M), [larger base](https://huggingface.co/minishlab/potion-base-32M), [retrieval variant](https://huggingface.co/minishlab/potion-retrieval-32M) and [multilingual variant](https://huggingface.co/minishlab/potion-multilingual-128M). [CITED: huggingface.co/minishlab/potion-base-8M] [CITED: huggingface.co/minishlab/potion-base-32M] [CITED: huggingface.co/minishlab/potion-retrieval-32M] [CITED: huggingface.co/minishlab/potion-multilingual-128M]

## Package Legitimacy Audit

No new package installation proposed. The optional [E5 route](https://huggingface.co/intfloat/multilingual-e5-small) adds dependencies. GSD's PyPI check returned SUS for torch and transformers due to release age and unavailable download counts. Exclude this route. [CITED: huggingface.co/intfloat/multilingual-e5-small] [VERIFIED: GSD package-legitimacy check]

## Architecture Patterns

Gold questions → runner → adapter → cached encoder → existing indexing and search → spans → saved scores → comparison and language tables. Stop on cache miss or invalid identity. [VERIFIED: bench/run.py:1-4] `Adapter.build(meetings, index) prepares the index. Adapter.query(text) returns` followed by `ranked (meeting_id, first, last) spans.`

For each adapter, delegate to the current build and query methods. Scope benchmark-only patches to the calls that resolve local backends. During build, substitute the store module's selector and loader. During query, extend the semantic module's identity map temporarily and substitute its loader. Restore bindings on error too. Use the same loading lifecycle as the reference and derive dimensions from each pinned model. [VERIFIED: src/mnv/store.py:465-500] `alias, backend = select_embedder(embedder_name, role=role)` and `embedder = load_embedder(alias, backend, remote_role, resources, stored_width)`. [VERIFIED: src/mnv/semantic.py:33-146] `_BACKENDS = {HashEmbedder.name: "hash", Model2VecEmbedder.name: "model2vec"}` and `return get_embedder(alias, quiet=quiet)`.

## Don't Hand-Roll

Reuse the project's scoring, aggregation and bootstrap. [VERIFIED: bench/run.py:75-80] `scores = score(row["relevant"], hits, (5, 10))` and `overall, excluded = aggregate([row["metrics"] for row in rows])`. [VERIFIED: bench/compare.py:28-31] `rng = np.random.default_rng(0)` and `samples = np.empty(10_000)`.

## Common Pitfalls

Use evidence meeting IDs to join languages. [VERIFIED: tests/eval/bench/README.md:3] “All questions are in English. The language column describes the meeting.” Check for missing joins and mixed evidence before aggregating. Compare by question ID and preserve exclusions. Use full precision for borderline decisions. [VERIFIED: bench/compare.py:57-62] `lines.append(f"{name} {gain:+.6f} (95% CI [{low:+.6f}, {high:+.6f}])")` and `change = f"{(y - x) / x:+.2%}" if x else "undefined"`.

## Code Examples

Use the existing adapter's literal package map and span lookup. [VERIFIED: bench/candidates/embeddings/current.py:9-28] `PACKAGES = {}` and `(hit.meeting_id, *self.positions[hit.item_type, hit.item_id])`.

## Environment Availability

Local probes returned uv 0.13.8 and Python 3.15.2. Confirm the interpreter actually selected by uv during execution. Model snapshots and pinned licenses remain execution checks. [VERIFIED: uv --version, python3 --version]

## Validation Architecture

Use pytest with fake encoders for adapter and restoration checks. Test a failed load, distinct vector widths, normalized outputs and ordered spans. Check the report against saved JSON separately. See 61-VALIDATION.md. [VERIFIED: pyproject.toml:44-47] `addopts = "-m 'not model'"`

## Security Domain

Apply input validation to candidate identifiers and model paths. Use trusted, pinned local snapshots and disable remote code. Authentication, sessions, access control and cryptography have no new interfaces in this local audit. [VERIFIED: bench/run.py:27-32] `parser.error("expected local adapter identifiers")` and `parser.error("unknown candidate")`.

## Sources and confidence

High confidence in local integration points from the inspected code. Publisher cards support the shortlist. Exact cache availability and measured quality remain open. No performance assumptions enter the decision.
