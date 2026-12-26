# Phase 59 — Benchmark runner and CI

## User Constraints

Use the working brief for ticket 153 (runner and CI). Follow group 2 only. The canonical references are `openspec/changes/audit-open-alternatives/proposal.md`, `design.md` (D3–D5) and `specs/benchmark/spec.md` in that change. Consult `openspec/specs/ci/spec.md` for the current workflow.

## Summary

Use the existing retrieval evaluator as the scoring oracle. The two fixture layouts differ. The default gold file is under `tests/eval/` while its transcripts are in `data/`. The larger set has its own meeting directory. [VERIFIED: tests/test_eval.py:20-35, `DATA = ROOT / "data"`; tests/test_benchmark.py:20-35, `BENCH = Path(__file__).parent / "eval" / "bench"`, `GOLD = BENCH / "retrieval-gold.jsonl"`, `(BENCH / "meetings").iterdir()`; tests/eval/retrieval-gold.jsonl:1, `"qid": "q01"`]

Use a matrix on the existing workflow to share setup across shards. Preserve the literal test step and its failure behavior. [VERIFIED: tests/test_ci_workflow.py:60-102, `run: uv run pytest`, `assert text.count(marker) == 1`; .github/workflows/ci.yml:12-29, `timeout-minutes: 10`]

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Candidate evaluation | Local CLI | Temporary index | Isolate each run from existing stores. |
| Comparison | Local CLI | JSON files | Keep measurements separate from statistical analysis. |
| Test partition | CI | pytest | Measure the full job, including setup. |

<phase_requirements>
## Phase Requirements

| ID | Reference | Research support |
|---|---|---|
| BEN-003 | Benchmark runner | Evaluator and comparison seams below |
| BEN-006 | CI time | Workflow constraints and timing evidence below |
</phase_requirements>

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep tests offline and intact. Use English for code comments and PRs. Keep local paths and secrets out of tracked files. Scope changes to this ticket. The UI media rule has no page changes to cover here. [VERIFIED: AGENTS.md:1-26, `uv run pytest`, `uv run ruff check .`]

## Standard Stack

Use the locked Python environment and standard library. The project already includes numerical operations and test tooling. [VERIFIED: pyproject.toml:6-34, `requires-python = ">=3.11"`, `"numpy>=2.4.6"`, `"pytest>=8"`, `"ruff>=0.6"`; uv.lock:1713-1714, `version = "9.2.0"`; uv.lock:2131-2132, `version = "0.17.6"`]

## Package Legitimacy Audit

No new package proposed. Exercise the missing-dependency path with a simulated unavailable import.

## Architecture Patterns

CLI → resolve trusted adapter → check declared dependencies → build temporary index → query each row → score → aggregate and serialize. A missing package exits before indexing. A second CLI reads the two JSON files → matches question IDs → computes differences → prints the comparison.

Use the current adapter to exercise the same retrieval path as the evaluator. Reuse the gold reader and scoring helpers. Keep question IDs attached to the score vectors and aggregate each tag from the same rows. [VERIFIED: src/mnv/retrieval_eval.py:43-64, `def read_gold(path, validator=valid_query_row):`; src/mnv/retrieval_eval.py:205-220, `metrics = score(row["relevant"], hits, args.k)`, `metrics, excluded = aggregate([row["metrics"] for row in rows], args.k)`]

## Don't Hand-Roll

Reuse the existing normalization and exclusion logic. The aggregator omits unavailable values per metric. Match the eligible pairs per metric before sampling. [VERIFIED: src/mnv/retrieval_eval.py:92-109, `values = [row[name] for row in rows if row.get(name) is not None]`]

## Common Pitfalls

- Avoid pairing by file order. Test reordered, duplicate and missing identifiers. Handle a zero cost baseline explicitly. Keep the comparison independent of current clock values.
- Count query samples before filtering quality rows. Measure actual temporary index files before cleanup. Normalize memory units by platform. Measure installed files for declared extras rather than the whole environment.
- Keep the workflow's current pinned setup and failure handling. Select disjoint shards through job-level pytest options. Compare the union of collected test IDs with the original collection and check the intersection. [VERIFIED: tests/test_ci_workflow.py:68-80, `assert conditions == [PYTEST_CONDITION]`; tests/test_ci_workflow.py:124-134, `assert len(uses) == 2`]
- Use the existing benchmark tests in one shard. The module fixture builds the hash index once and checks the result against saved metrics. [VERIFIED: tests/test_benchmark.py:62-80, `env.setenv("MNV_EMBEDDER", "hash")`, `env.setenv("HF_HUB_OFFLINE", "1")`; tests/test_benchmark.py:290-312, `check_floors(hash_metrics, baseline["hash"]["metrics"])`]

## Code Examples

Use the reference invocation in the hash fixture for the independent CLI comparison. [VERIFIED: tests/test_benchmark.py:68-74, `"ingest", str(BENCH / "meetings"), "--embedder", "hash", "--store", str(store)`, `"eval", "retrieval", "--gold", str(GOLD), "--store", str(store), "--json"`]

## Assumptions Log

No assumed package or external service behavior. Measure shard balance on the hosted runner.

## Environment Availability

Local probes returned uv 0.13.8, Python 3.15.2, OpenSpec 1.16.0 and GitHub CLI 2.104.0. Use the project's locked interpreter for testing. [VERIFIED: local version commands; .github/workflows/ci.yml:19-24, `python-version: "3.11"`, `uv sync --locked`]

## Validation Architecture

The default collection starts under the tests directory. Add an explicit discovery bridge for tests under the new directory if needed. [VERIFIED: pyproject.toml:44-47, `testpaths = ["tests"]`, `addopts = "-m 'not model'"`]

| ID | Test | Command or evidence |
|---|---|---|
| BEN-003 | New integration tests | Run focused runner and comparison tests, then the independent evaluator on both sets. |
| BEN-002 | Existing regression checks | `uv run pytest tests/test_benchmark.py -x` |
| BEN-006 | Existing workflow tests | `uv run pytest tests/test_ci_workflow.py -x` |
| BEN-006 | Hosted timing | Inspect each job for the last three PR runs after publication. Record run and job IDs, timestamps, timeout and margin. |

Run focused tests per task and the complete offline suite before verification. Check Ruff, strict OpenSpec validation and the dependency diff. The hosted timing check depends on PR evidence.

## Security Domain

Apply input validation to adapter names and JSON records. Reject traversal and avoid shell interpolation. Keep workflow access read-only. Authentication, session management and cryptographic changes are outside this local CLI scope. [VERIFIED: .github/workflows/ci.yml:8-18, `contents: read`, `persist-credentials: false`]

## Sources

The repository files cited above provide the implementation evidence. The active change and CI specification govern the scope. Hosted job duration remains an execution-time observation.
