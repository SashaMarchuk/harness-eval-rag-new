# Phase 52 research

## User Constraints

Use the ticket 137 working brief and the operator's planning slot handoff. Keep implementation and tests parallel.

## Summary

Follow the same validation path through both CLI entry points. Trace the ranked alternatives and dictionary scores before choosing a fix. The small-list decision can end the search early. [VERIFIED: src/mnv/enrich.py:141-208] `if local:` followed by `return True`.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Evidence |
| --- | --- | --- | --- |
| Live validation | CLI backend | Recorded provider | [VERIFIED: src/mnv/enrich.py:539-548] `check = partial(segment_check, language=work.language)` |
| Replay | CLI backend | Local storage | [VERIFIED: src/mnv/enrich.py:373-377] `if not validated.drops and _segment_language_valid(reply, language):` |

## Project Constraints (from AGENTS.md)

Use GSD, cite OpenSpec IDs, preserve tests, keep work offline and scoped, avoid local paths and secrets, and use English comments. [VERIFIED: AGENTS.md:7-31] `Every change comes with tests. Never skip or weaken a test.`

## Phase Requirements

See ENR-002, ENR-001, ENR-005 and CFG-006 in the linked enrichment and archived provider specs. [VERIFIED: openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md:36-36] `### Requirement: ENR-002 Segment and meeting results`

## Standard Stack

Reuse the locked environment. [VERIFIED: uv.lock:1487-1488] `py3langid` `0.4.0` and [VERIFIED: uv.lock:2349-2350] `wordfreq` `3.1.1`. No new packages.

## Architecture Patterns

Recorded reply or cache candidate → field checks → accept or retry. Use the shared short-text decision. [VERIFIED: src/mnv/enrich.py:249-250] `return language.accepts(reply["title"]) and language.accepts(reply["summary"])`

## Don't Hand-Roll

Reuse the existing recorded provider, cache keys and correction logic. [VERIFIED: tests/test_enrich_cache.py:185-199] `cache.write(key, {**good, field: value})`

## Common Pitfalls

Check the early return and the detector's candidate cutoff independently. Preserve name context and compound handling. [VERIFIED: src/mnv/enrich.py:141-196] `ranked[:10]` and `unknown <= transcript_words`.

## Code Examples

Extend the existing parameter matrices. [VERIFIED: tests/test_enrich_publication.py:310-315] `bad = {**good, field: foreign_text}`. Compare the seeded store and cache after failure. [VERIFIED: tests/test_enrich_publication.py:350-365] `assert cached_replies(tmp_path) == original_cache`.

## Environment Availability

The shell reports uv 0.13.8 and Python 3.15.2. Local pytest and Ruff launchers were absent at inspection. Resolve the locked environment offline during execution. [VERIFIED: pyproject.toml:6-6] `requires-python = ">=3.11"`

## Validation Architecture

Use the three task checks in the phase validation file. Existing CLI fixtures support the new cases. [VERIFIED: tests/test_enrich_cache.py:195-201] `for _ in range(2):`

## Security Domain

Input validation applies to both sources. Retain existing schema and evidence checks. [VERIFIED: openspec/changes/add-enrichment-and-access/design.md:9-9] `LLM output is untrusted.`

## Sources and confidence

High confidence in the shared paths from local code and fixtures. Confirm the precise scoring branch during execution. No unresolved scope decisions.
