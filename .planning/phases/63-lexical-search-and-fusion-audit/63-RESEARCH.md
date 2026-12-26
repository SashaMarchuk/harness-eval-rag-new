# Phase 63 — Lexical search and fusion audit

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

## Implementation Decisions

### Fusion tuning

- Use the 20 older questions in `tests/eval/retrieval-gold.jsonl` with `data/`. The operator chose this separate set. The current eval spec and `bench/run.py` confirm the pairing.
- Use mean recall@5 as the tuning objective because design D4 uses that metric. Check for ties because design D1 records saturation. Document the grid and tie handling. Freeze the weight before evaluating the 240 milestone 10 questions.

### Recommendation

- Apply design D4 first. The operator's update ranks qualifying candidates by highest recall@5 lower confidence bound, then largest qualifying relative cost reduction, then candidate name. List all qualifiers and explain the tie-break.

### Runner integration

- Use the working brief's one-change comparisons against current BM25 and reciprocal rank fusion. Pass `--set tests/eval/bench` explicitly. Allow the exact area `lexical-fusion` in `bench/run.py` while retaining candidate name checks.
- Use the `cross-language` tag for non-English meetings. The benchmark README identifies 54 rows and English questions throughout.
- Follow the operator's repeat-run guidance for individual questions, aggregates and tags. Record fresh costs separately.

### Deferred Ideas

## Deferred Ideas

Replacement work belongs to a separate ticket.

</user_constraints>

## Summary

Use the existing adapter for the reference and isolate each substitution in the benchmark. [VERIFIED: bench/candidates/embeddings/current.py:9-30] “PACKAGES = {}” and “hits = find(self.stores, text, self.filters, 10, role=self.role)”.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Evidence |
|---|---|---|---|
| Ranking | Local adapter | Store | [VERIFIED: src/mnv/find.py:409-465] “loaded = load_candidates(conn, filters)” |
| Measurement | Runner | Local files | [VERIFIED: bench/run.py:65-92] “scores = score(row["relevant"], hits, (5, 10))” |
| Comparison | CLI | Saved reports | [VERIFIED: bench/compare.py:40-64] “differences.append(number(y) - number(x))” |

<phase_requirements>
## Phase Requirements

BEN-004 group 6, BEN-003, BEN-001, EVAL-003. See canonical references in the phase context and ticket 157 operator updates.
</phase_requirements>

## Project Constraints (from AGENTS.md)

[VERIFIED: AGENTS.md:7-27] Use GSD, cite OpenSpec IDs, keep tests offline and add regression coverage. Preserve test gates, use English, omit machine paths and restrict changes to the ticket. Use the shared planning slot for state, roadmap and requirements writes.

## Standard Stack

[VERIFIED: pyproject.toml:1-47] “license = "MIT"”, “version = "0.1.0"”, “duckdb==2.0.1”, “model2vec==0.12.1”. Use the pinned model only from local cache for manual runs. Record actual runtime and package versions at execution.

## Package Legitimacy Audit

| PyPI metadata | Upstream | Release | GSD verdict |
|---|---|---|---|
| [CITED: https://pypi.org/pypi/bm25s/json] bm25s 0.3.17, MIT classifier | https://github.com/xhluca/bm25s | 2026-11-27 | SUS, too-new and unknown-downloads |
| [CITED: https://pypi.org/pypi/tantivy/json] tantivy 0.27.0, MIT expression | https://github.com/quickwit-oss/tantivy-py | 2026-10-22 | SUS, unknown-downloads |

GSD package-legitimacy check flagged both ticket-selected packages. No packages removed. Require human verification before installation under the GSD package gate. Verify the selected release, wheel compatibility, license and upstream before use. Registry metadata alone does not establish safety. No install during planning.

## Architecture Patterns

Inputs → adapter build → query → lexical and vector scores → fusion → ordered spans → shared scoring → JSON → paired comparison.

[VERIFIED: bench/run.py:27-56] “if not all(name.isidentifier() for name in (args.area, args.candidate)):” rejects the hyphenated area. Make the narrow exception and retain path checks. Keep literal package declarations and check missing dependencies before import. Use the existing reference adapter or share its implementation.

[VERIFIED: src/mnv/find.py:29-35,202-247] “RRF_K = 60”, “LIST_SIZE = 50”, “DEFAULT_TYPE = "window"”. Preserve positive lexical matches, vector candidates, the cutoff and stable ID ordering. Keep the reference path intact. Use the same query tokens and eligible windows for all engines. Map external document IDs back to original spans.

## Don't Hand-Roll

[VERIFIED: bench/run.py:65-92] “overall, excluded = aggregate([row["metrics"] for row in rows])”. Reuse the runner and compare CLI. Include persistent candidate files beneath the measured index directory. Match time boundaries across adapters.

## Common Pitfalls

[VERIFIED: bench/compare.py:28-64] “change = f"{(y - x) / x:+.2%}" if x else "undefined"”. Never infer a reduction from a zero baseline. Compare full precision near D4 boundaries. Include tie cases and an empty eligible set in the decision checks.

[VERIFIED: tests/eval/bench/README.md:3-22] “All questions are in English.” and “| cross-language | 54 |”. Label the slice by meeting language. Keep the old tuning set separate. Freeze the weight before opening the evaluation labels. Define a deterministic grid, tie rule, score normalization and missing-score policy. Test zero spread and empty lexical lists.

## Code Examples

[VERIFIED: bench/run.py:95-110] “if args.set.resolve() == ROOT / "tests/eval":” selects the older corpus. Pass the evaluation directory explicitly for every saved run. Use the same command for a fresh output path on replay.

## Environment Availability

Local probes returned uv 0.13.8, system Python 3.15.2 with SQLite 3.54.1 and OpenSpec 1.16.0. No project virtual environment observed. The pip executable was unavailable, so use the PyPI JSON metadata above. Check FTS5 support in the actual uv interpreter and verify cached weights at execution. Record unavailable measurements with reasons.

## Validation Architecture

[VERIFIED: pyproject.toml:44-47] “testpaths = ["tests"]” and “addopts = "-m 'not model'"”. Run focused bench tests explicitly, then the full suite. Use hash fixtures for tests and separate manual measurements. See phase validation map.

## Security Domain

Local CLI only. ASVS V5 applies to inputs. V2, V3, V4 and V6 have no new service boundary here. Test traversal rejection, bind SQLite query values and escape search syntax. Check punctuation, multilingual tokens and empty inputs. Avoid executing untrusted adapter paths.

## Assumptions Log

No package compatibility or measured outcome assumed. Verify exact runtime details at execution.

## Sources

Phase context, linked OpenSpec documents, runner, comparator, search implementation and registry links above. Research date 2026-12-26. Recheck package metadata before installation.
