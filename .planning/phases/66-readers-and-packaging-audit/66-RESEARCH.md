# Phase 66 — Readers and packaging audit

## User Constraints

Use the ticket 160 working brief and the audit-open-alternatives design, task group 9. Keep package selection and runner availability checks in execution. [VERIFIED: openspec/changes/audit-open-alternatives/tasks.md, group 9]

## Summary

Trace a reader from a fixture through the comparison command. Trace an installation from a fresh directory through a verified search hit. Keep the stable comparison separate from variable timings. [VERIFIED: src/mnv/cli.py:607-626, bench/run.py:65-92]

## Architectural Responsibility Map

| Capability | Owner | Evidence |
| --- | --- | --- |
| Parsing | Local Python reader | `read_transcript` delegates to `parse_transcript_bytes`. [VERIFIED: src/mnv/ingest.py:55-74] |
| Retrieval | Benchmark adapter | `adapter.build(meetings, index)` precedes `adapter.query(row["query"])`. [VERIFIED: bench/run.py:65-74] |
| Packaging | Isolated platform process | Check for a ranked hit because `if not hits:` also leads to `return 0`. [VERIFIED: src/mnv/cli.py:619-626] |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep changes scoped, comments in English, paths portable and tests offline. Add tests for each change. Preserve existing checks. Exclude secrets and local paths. [VERIFIED: AGENTS.md:7-25]

<phase_requirements>

## Phase Requirements

| ID | Research support |
| --- | --- |
| BEN-004 | Reader comparison and installation traces below |
| BEN-001, BEN-003 | Explicit set selection and adapter integration |

</phase_requirements>

## Standard Stack

Reuse the existing Python runner. Pass `--set tests/eval/bench` explicitly because the runner defaults to `default=ROOT / "tests/eval"`. [VERIFIED: bench/run.py:95-110]

## Package Legitimacy Audit

No new package is selected or installed by this research. Check candidate provenance, registry, license and release before execution. Keep extras isolated per design D3. [VERIFIED: openspec/changes/audit-open-alternatives/design.md, D3]

## Architecture Patterns

For each export, record the published format source and independently author the expected ordered utterances. Compare the fields `speaker`, `start_seconds`, `text` and `end_seconds` where present. Preserve missing values and record precision differences. Treat errors as failures in the denominator. [VERIFIED: src/mnv/ingest.py:22-31]

Use the same parsing function for fixture scoring and the candidate adapter. In the benchmark process only, scope substitution of the store's imported parser to index creation and restore it on error. Check that the candidate parser actually ran. The store calls `parse_transcript_bytes(raw, filename=source.name, meeting_id=source.stem)` before insertion. [VERIFIED: src/mnv/store.py:296-311]

For packaging, run the installed artifact against the same synthetic input. Measure compressed transfer bytes separately from installed bytes. Record the cache policy, platform, runtime and exact command sequence. Reuse the runner's scoring for installed candidates and account for child memory separately. [VERIFIED: bench/run.py:59-92]

## Don't Hand-Roll

Use the existing scoring, tag aggregation and index builds. Compare stable reader outcomes independently of timing fields. The runner returns `"metrics"`, `"rows"`, `"tags"` and `"costs"`. [VERIFIED: bench/run.py:65-92]

## Common Pitfalls

Declare a literal `PACKAGES` mapping for each adapter. The runner reads it through `ast.literal_eval` and checks imports before loading the adapter. [VERIFIED: bench/run.py:27-56]

Use explicit platform evidence. A Linux container on a Mac measures a Linux guest. Check the guest OS and architecture independently. [VERIFIED: openspec/changes/audit-open-alternatives/design.md, D5]

## Code Examples

Adapt the documented `mnv index data` and `mnv search "billing"` sequence to a synthetic directory and known query. Invoke the installed executable directly to avoid resolving the checkout environment. [VERIFIED: README.md:9]

## Environment Availability

The planning shell reports uv 0.13.8, Python 3.15.2 and Docker CLI 29.9.3. The shell lookup returned `pipx not found`. Provision it in an isolated environment. Check actual platform access and compatible Python versions during execution. [VERIFIED: which uv pipx docker python3, uv --version, python3 --version, docker --version]

## Validation Architecture

| ID | Check | Command |
| --- | --- | --- |
| BEN-004 | Fixture mismatches, stable reruns, simulated installation failures, table reconciliation | Proposed `uv run pytest bench/test_readers.py bench/test_packaging.py -x` |
| BEN-003 | Adapter contract | `uv run pytest bench/test_run.py -x` |

Run focused checks per task. Run the full offline suite, Ruff and strict OpenSpec validation at the phase gate. Include benchmark tests explicitly because `testpaths = ["tests"]`. Keep actual installs and transfer timing manual. [VERIFIED: pyproject.toml:44-47]

## Security Domain

Apply input validation to fixture paths, candidate names and subprocess arguments. Use fixed argument lists, temporary directories and sanitized logs. Authentication, sessions, access control and cryptography are outside the local comparison. [VERIFIED: bench/run.py:27-32, 109-110]

## Sources

Repository sources cited inline. Consult the canonical benchmark specification for BEN-001, BEN-003 and BEN-004.

## Metadata

Research date 2026-12-26. High confidence in the local interfaces. Recheck platform and candidate availability at execution.
