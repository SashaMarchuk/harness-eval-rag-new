# Phase 71 — Doctor research

## User Constraints

Use the ticket brief and the canonical references below. Limit work to group 2.

<canonical_refs>
openspec/changes/first-answer-in-minutes/proposal.md
openspec/changes/first-answer-in-minutes/design.md
openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md
</canonical_refs>

## Project Constraints (from AGENTS.md)

Use GSD, keep requirement text in OpenSpec and leave specs untouched. Use English, omit local user paths, add tests without weakening existing coverage, and run offline with synthetic inputs. Apply the media rule only for page changes. [VERIFIED: AGENTS.md:7-26]

<phase_requirements>
## Phase Requirements

| ID | Source | Research support |
|---|---|---|
| ONB-002 | Onboarding delta | CLI dispatch and validation map below |
</phase_requirements>

## Summary

The main entry point loads configuration before dispatch. Extract shared validation from the existing command and route Doctor configuration errors at the loading boundary. Keep the existing command's printing separate. [VERIFIED: src/mnv/cli.py:407-425,464-485] `config = load_config(args.config)` precedes `return _dispatch(args, config, secrets)`.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Diagnostics | CLI | Configuration | Reuse `config.missing_environment(os.environ)`, `config.validate_complete()` and `config.validate_sources()`. [VERIFIED: src/mnv/cli.py:464-485] |
| Storage | Local reader | CLI | Use `open_store_reader` with `read_only=True` and close the connection. [VERIFIED: src/mnv/store.py:75-92] |
| MCP | Server factory | CLI | Construct `create_server` without entering `.run(transport="stdio")`. [VERIFIED: src/mnv/cli.py:506-510] |

## Standard Stack

Use the existing project environment and test runner. No new packages. [VERIFIED: pyproject.toml:44-47] `addopts = "-m 'not model'"`.

## Architecture Patterns

Parse → load and validate → resolve local checks → conditionally probe remote roles → render sanitized diagnostics. Inspect `data_dir`, `index_dir` and `collections` through the loaded configuration. [VERIFIED: src/mnv/config.py:395-410]

## Don't Hand-Roll

Use `select_embedder` before any initialization. For cached model inspection use the existing `local_files_only` and `quiet` arguments. Exercise the missing-cache branch with a test double. [VERIFIED: src/mnv/embeddings.py:85-115]

## Common Pitfalls

The provider client reads `max_retries` and enters `while True:` in its POST path. Avoid retrying probes and count actual transport attempts across shared roles. [VERIFIED: src/mnv/providers.py:105-141,165-192]

## Security Domain

Apply input validation and diagnostic redaction at the CLI boundary. Reuse the URL rules that reject `url.userinfo or url.query or url.fragment`. Avoid raw exception text, request headers and response bodies. Test both output streams with synthetic credentials. [VERIFIED: src/mnv/providers.py:72-84] [VERIFIED: src/mnv/cli.py:411-419] `credential_values(config.diagnostic_credential_names, os.environ)`.

## Validation Architecture

Use `offline_network` and the existing `httpx.MockTransport` fixture pattern. [VERIFIED: tests/conftest.py:35-65] Use CLI subprocess checks for output and exit status. [VERIFIED: tests/test_cli_config.py:14-30] `capture_output=True`.

| ID | Scenario reference | Target |
|---|---|---|
| ONB-002 | Unknown key | Configuration loading |
| ONB-002 | Unreachable provider | Transport failure and redaction |
| ONB-002 | Healthy setup | Synthetic index and cache branches |
| ONB-002 | Main paragraph | Output parsing and request counters |
| ONB-003 | Error table | Doctor usage row only |

Wave 0 target is a dedicated Doctor test module. Run its tests per task and use the full offline suite per wave. Use the documented project commands for final checks.

## Environment Availability

Local version probes returned `uv 0.13.8` and `1.16.0` for OpenSpec. No service probes performed.

## Sources

Local source ranges above and canonical references. High confidence in the inspected interfaces. No new dependencies or external research needed.
