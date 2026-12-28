# Phase 90 — Public QMSum benchmark research

<user_constraints>
## User Constraints

See [locked decisions and deferrals](90-CONTEXT.md#implementation-decisions) and [lead record](90-DISCUSSION-LOG.md). The repository keeps requirement text in OpenSpec.
</user_constraints>

## Summary

Use the existing retrieval evaluator for both scopes. Partition its numeric rows by split and aggregate all rows for each overall score. [VERIFIED: src/mnv/retrieval_eval.py:205-225] The report returns `"rows": rows` and display uses `f"{value:.2f}"`.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Acquisition and conversion | Benchmark CLI | Temporary storage | Isolate public inputs |
| Scoring | Existing evaluator | Temporary index | Reuse position lookup |
| Comparison | Benchmark CLI | Weekly workflow | Share a single gate |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep changes and tests within scope. Use English, avoid local paths, retain all tests and keep tests and CI free of model downloads. Run pytest and Ruff. Leave archival to closeout. [VERIFIED: AGENTS.md:7-28]

<phase_requirements>
## Phase Requirements

| ID | Source | Research support |
|---|---|---|
| QLT-003 | openspec/changes/quality-and-security/specs/scale/spec.md | D4, validation matrix |
| EVAL-003 | openspec/specs/eval/spec.md | Gold and scoring |
| BEN-001 | openspec/specs/benchmark/spec.md | Separate synthetic set |
</phase_requirements>

## Standard Stack

Use Python standard library for temporary storage, hashing and JSON. Reuse the locked pytest and Ruff versions. [VERIFIED: uv.lock:1887-1888] `name = "pytest"`, `version = "9.2.0"`. [VERIFIED: uv.lock:2318-2319] `name = "ruff"`, `version = "0.17.6"`. No new dependencies proposed.

## Architecture Patterns

Pinned manifest → fetch bytes → verify complete batch → convert to temporary inputs → index → evaluate both scopes → aggregate → compare or record. Stop at the first verification error. Inspect the upstream layout and licensing during execution. Use fixed manifest paths and keep output limited to aggregate statistics and provenance.

## Don't Hand-Roll

Use `read_gold` to validate generated rows. [VERIFIED: src/mnv/retrieval_eval.py:52-65] `def read_gold(path, validator=valid_query_row):`. Use the current evaluator with JSON output and group by stable query ID. [VERIFIED: src/mnv/retrieval_eval.py:308-317] `return json.dumps(report) if args.json else _text(report)`.

## Common Pitfalls

- Check that ingestion preserves turn count and order. Normalize embedded newlines and test consecutive turns by one speaker. See src/mnv/ingest.py:265-275 and ING-001.
- Verify indexed meeting IDs and position boundaries against the generated gold. [VERIFIED: src/mnv/retrieval_eval.py:29-36] `type(first) is int and type(last) is int and 1 <= first <= last`. [VERIFIED: src/mnv/retrieval_eval.py:139-142] `min(a.position), max(b.position)`.
- Check excluded counts and reject missing scores. Compare decimal values from numeric reports at the boundary. Use unequal split sizes to detect averaging split means.

## Code Examples

Reuse `aggregate([row["metrics"] for row in rows], args.k)` on each row group. [VERIFIED: src/mnv/retrieval_eval.py:218]

## Environment Availability

Local version probes returned uv 0.13.8, Python 3.15.2 and OpenSpec 1.16.0. [VERIFIED: uv --version, python3 --version, openspec --version] Use the project environment. Check cached weights during execution.

## Validation Architecture

[VERIFIED: pyproject.toml:46-49] `testpaths = ["tests"]`, `addopts = "-m 'not model'"`. Add synthetic fixtures and tests under tests. Run `uv run --offline pytest tests/test_qmsum.py` per task and `uv run --offline pytest` at phase completion.

| ID | Check | Method |
|---|---|---|
| QLT-003 | Mapping | Offline fixture through gold reader and index |
| QLT-003 | Checksum mismatch | Offline CLI with corrupt final file and conversion spy |
| QLT-003 | Lead decisions | Offline scope, split and comparison boundary tests |
| QLT-003 | Baseline | Manual public download and local model runs during execution |

## Security Domain

Apply input validation and integrity checks at the download boundary. Use a private temporary directory, fixed paths and standard hashing. Restrict workflow permissions to read access. Keep raw queries, transcripts and local paths outside audit output.

## Sources and confidence

High confidence in local interfaces from the cited code and [canonical references](90-CONTEXT.md#canonical-references). Upstream content, model cache availability and hosted timings remain unmeasured. No external assumptions or open decisions.
