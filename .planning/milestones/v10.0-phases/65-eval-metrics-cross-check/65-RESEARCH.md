# Phase 65 metrics research

## User Constraints

Ticket 159 (metrics audit) uses task group 8 and design D3–D5. No phase context file was supplied.

## Project Constraints (from AGENTS.md)

Use GSD, cite OpenSpec, keep tests offline, add regression tests and keep local paths out of tracked files. Use English. Run pytest and Ruff. Preserve the existing tests.

<phase_requirements>
## Phase Requirements

BEN-004 (area audits), metrics scenario. See the benchmark delta spec for BEN-001 and BEN-003 references.
</phase_requirements>

## Summary

Use one shared ranking path and dispatch scoring separately. [VERIFIED: bench/run.py:72-76] `scores = score(row["relevant"], hits, (5, 10))` currently fixes the scorer. Preserve this default for other areas.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Ranking | Local runner | Existing adapter | Share input order |
| Scoring | Candidate adapter | Library | Isolate metric differences |
| Comparison | Local CLI | JSON reports | Pair by question |

## Standard Stack

Use the existing Python runner. Registry versions below came from `python3 -m pip index versions`. They are leads for compatibility checks. No packages were installed.

## Package Legitimacy Audit

GSD package-legitimacy check for PyPI returned the following. Each flagged package needs a human verification checkpoint before installation. Unknown downloads triggered all three flags. The third also lacked repository metadata.

| Package | Version | Published | Downloads | Source | Verdict | Disposition |
|---|---|---|---|---|---|---|
| ranx | 0.3.21 | 2025-08-07 | Unknown | [Project](https://github.com/AmenRa/ranx) | SUS | Verify first |
| pytrec_eval | 0.5 | 2020-09-07 | Unknown | [Project](https://github.com/cvangysel/pytrec_eval) | SUS | Verify first |
| ir-measures | 0.4.3 | 2025-11-25 | Unknown | [Project](https://github.com/terrierteam/ir_measures) | SUS | Verify first |

## Architecture Patterns

Gold and ordered spans → shared overlap mapping → current or library scorer → aggregation → paired comparison. Use stable rank IDs and strictly descending scores to avoid library tie ordering.

## Don't Hand-Roll

Reuse the existing aggregation and comparison functions. [VERIFIED: bench/compare.py:26-28] `rng = np.random.default_rng(0)` and `samples = np.empty(10_000)`.

## Common Pitfalls

One hit can cover multiple ranges. [VERIFIED: src/mnv/retrieval_eval.py:81-85] `credited.add(index)` and `gain = max(gain, item.get("grade", 1))`. Test multiple overlaps, repeated hits, graded relevance and empty gold separately. Preserve unseen judgments in the denominator. Record any loss from mapping ranges to documents.

## Code Examples

Use `aggregate([row["metrics"] for row in rows])` [VERIFIED: bench/run.py:80-80] for the overall report.

## Environment Availability

Local version probes returned uv 0.13.8 and Python 3.15.2. Check the actual project interpreter and candidate compatibility before running.

## Validation Architecture

The default test path is `testpaths = ["tests"]` [VERIFIED: pyproject.toml:44-45]. Run bench tests explicitly. Add offline scorer dispatch and overlap fixtures for BEN-004. Use manual candidate runs for external libraries and repeat comparisons from saved files.

## Security Domain

Input validation applies to adapter names and report data. Preserve the runner's local path checks. Authentication, sessions, access control and cryptography fall outside this local CLI change.

## Sources

Repository runner, comparator, retrieval evaluator, benchmark delta and design. Package sources and registry probes appear above.

## Metadata

Research date 2026-12-26. High confidence in local scoring behavior. Candidate compatibility remains open.
