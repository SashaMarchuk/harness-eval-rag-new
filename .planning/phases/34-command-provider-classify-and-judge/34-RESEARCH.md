# Phase 34 — Command provider, classify and judge

## User Constraints

Follow task group 3 and the phase references below. Keep requirement text in OpenSpec. [VERIFIED: AGENTS.md:21-26]

<canonical_refs>

- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md

</canonical_refs>

<phase_requirements>

| ID | Canonical section in the providers delta | Planning focus |
|---|---|---|
| CFG-007 | Command provider, lines 95–125 | Command transport, generic structured calls, documentation |
| CFG-008 | Classify contract, lines 127–138 | Role prompt, schema and result |
| CFG-009 | Judge contract, lines 140–151 | Rubric table, schema and correction |

</phase_requirements>

## Summary

Extend the structured-call path with a command transport. Keep the HTTP negotiation inside the OpenAI adapter and share the exact JSON parser, schema checks and single correction loop. The current public entry point accepts an OpenAI client, messages, a schema and an optional check. Fractional results retain wire precision as decimals. [VERIFIED: src/mnv/provider_json.py:87-125]

## Architectural Responsibility Map

| Capability | Owner | Integration |
|---|---|---|
| Select a configured chat provider | Python role API | Take a loaded config and resolve the requested role at call time. |
| Produce candidate output | Command or HTTP adapter | Command adapter owns child lifetime and output selection. HTTP adapter owns format negotiation. |
| Validate, correct, return | Structured response layer | Share the same validation across adapters. |
| Construct prompts and return domain results | Classify and judge functions | Keep rubric wording and version in one module. |

## Standard Stack

Use Python subprocess and tempfile with the existing project dependencies. The project declares `requires-python = ">=3.11"`, `"httpx==0.29.0"` and `"jsonschema==4.26.0"`. No additional installation is proposed. [VERIFIED: pyproject.toml:6-16]

## Architecture Patterns

1. Keep the public `chat_json` interface compatible. Extract the request callback inside its validation loop. Parse a wrapper with the existing exact-number handling, resolve dotted components, and validate the selected value. Avoid a round trip through floating point. Invalid wrapper shapes, missing fields and malformed candidate JSON should enter the same correction loop. A failed child process or timeout is an execution error. [VERIFIED: src/mnv/provider_json.py:72-111,126-156]
2. Use the config field declarations for defaults. Current definitions include `"timeout_s": Field(_positive_number, default=600)`, `"max_concurrency": Field(_positive_int, default=1)` and `"output_field": Field(_nonempty)`. Share a bounded semaphore across equivalent configured role instances. The existing HTTP implementation shows the lifetime and locking pattern. [VERIFIED: src/mnv/config.py:109-114] [VERIFIED: src/mnv/providers.py:23-39]
3. Use one temporary directory per process invocation. Expand only the three known placeholders, in a single pass over each original argument. Keep unrelated braces, empty arguments, and argument boundaries intact. Select the output source from the original template and create a fresh output path for each correction. Keep the prompt on stdin. [VERIFIED: openspec/changes/add-providers-and-readers/specs/providers/spec.md:95-116]
4. Expose classify and judge through a loaded config, with the schema and prompt independent of the chosen adapter. Build a marked data block using delimiters absent from the payload, or escape the delimiters consistently. Validate exact numbers before converting the public result. Keep fixed rubric wording in code beside a version. Exercise both public functions with a fake command and fake HTTP transport. [VERIFIED: openspec/changes/add-providers-and-readers/specs/providers/spec.md:127-151]

## Code Examples

Suggested child-process boundary, after constructing the argv and prompt:

```python
completed = subprocess.run(
    argv, input=prompt, capture_output=True, encoding="utf-8",
    timeout=timeout_s, shell=False, check=False,
)
```

Check the exit status before reading a reply. Translate launch, timeout, decoding and output-file errors into a safe provider diagnostic. Preserve an ordinary failing child's exit status and stderr tail. Handle redaction before truncation so a multiline credential cannot leak through the retained tail. The config exposes `diagnostic_credential_names`, `credential_values` and `redact_diagnostic`. [VERIFIED: src/mnv/config.py:148-156,205-210,227-236]

## Don't Hand-Roll

Reuse the loader for both README snippets and application calls. Reuse the existing schema validator and correction-message builder. Preserve the existing HTTP fallback cache. [VERIFIED: tests/test_config_docs.py:82-92] [VERIFIED: src/mnv/provider_json.py:18-30,34-67,114-156]

## Common Pitfalls

- A validator that checks a parsed wrapper via ordinary floats can accept a probability just above one. Include an exact-decimal boundary test on the wrapped path. [VERIFIED: src/mnv/provider_json.py:76-98]
- A semaphore owned by each invocation cannot enforce a limit across independent clients. Use overlapping fake processes and a synchronization signal to verify the limit. [VERIFIED: src/mnv/providers.py:23-39]
- Replaying an earlier output file can make a correction appear successful when the child omits output. Test a child that exits successfully without writing its designated file.
- Keep README YAML parseable. Quote brace placeholders in flow sequences and test both documented commands by loading the actual fenced blocks. Verify local-text guidance and installation notes in the same documentation change. [VERIFIED: tests/test_config_docs.py:82-92] [VERIFIED: openspec/changes/add-providers-and-readers/tasks.md:17-19]

## Validation Architecture

| Scope | Test work | Suggested command |
|---|---|---|
| CFG-007 | Add a temporary Python child launched with the current interpreter. Cover stdin, placeholders, file precedence, nested fields, literal argv, stderr, timeout, concurrency, cleanup and invalid replies. Check embed rejection at the config-check CLI. | `uv run pytest -q tests/test_command_provider.py tests/test_config.py` |
| CFG-008 and CFG-009 | Add backend-parametrized role tests. Inspect received prompt boundaries, required fields, type and numeric boundaries, rubric wording, invalid inputs, correction count and exhaustion. | `uv run pytest -q tests/test_role_contracts.py tests/test_openai_json.py` |
| Documentation | Extend the existing fixture-driven README tests. | `uv run pytest -q tests/test_config_docs.py` |
| Merge | Run existing offline suite, then lint. | `uv run pytest` and `uv run ruff check .` |

The first two proposed test modules are Wave 0 additions. Use a local Python child and the repository’s HTTP fake without requiring CLI-agent installations. Run focused cases per task and the full suite per wave. The project declares `"pytest>=8"` and `addopts = "-m 'not model'"`. [VERIFIED: pyproject.toml:22-26,36-39]

## Security Domain

Apply input validation to provider replies, command placeholders and role inputs. Treat meeting text and subprocess output as data. Limit diagnostic disclosure and keep temporary data scoped to the call. This phase introduces no authentication, session, crypto or access-control surface in the proposed design. [VERIFIED: openspec/changes/add-providers-and-readers/design.md, D1 and D3]

## Project Constraints (from AGENTS.md)

Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Preserve optional providers, the pinned local embedder and offline tests. Test each change and preserve existing tests. Stay within the ticket, keep tracked paths portable, use English for comments and PRs, and include PR media for visible page changes. [VERIFIED: AGENTS.md:7-19]

Keep requirements exclusively in OpenSpec. Read the delta before planning, implementation and verification. Preserve its IDs and titles in milestone references. Include canonical refs in GSD discussion and plans. Implement through GSD. Archive after the milestone PR merges. [VERIFIED: AGENTS.md:21-26]

## Environment and Confidence

Observed locally on 2026-12-11: uv 0.13.8 and system Python 3.15.2. Research used repository sources and did not run the product suite. Confidence is high for existing interfaces and contract mapping. The role API shape and precise rubric wording are implementation recommendations for the planner.
