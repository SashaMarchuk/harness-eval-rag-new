# Phase 32 configuration and roles

## User Constraints

Phase 32 covers task group 1. Use the linked OpenSpec scenarios as the acceptance criteria. The roadmap assigns “CFG-001, CFG-002, CFG-003” to this phase and “CFG-004, CFG-005, CFG-006, EMB-001” to phase 33. [VERIFIED: .planning/ROADMAP.md:25-33,46-54]

<canonical_refs>

- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md

</canonical_refs>

## Summary

Build a configuration reader and validate it through the CLI before any provider is constructed. Use a shared description of accepted fields and defaults for file validation, environment overrides and comparison with the README table. Keep the YAML loader private to the configuration module. These are implementation recommendations.

## Architectural Responsibility Map

| Owner | Recommended responsibility |
|---|---|
| CLI | Select the requested file, dispatch the check, report sanitized errors and return the status. |
| Configuration module | Read YAML, merge scalar overrides, validate paths and types, expose provider descriptions and check named variables. |
| Ingest CLI boundary | Check whether its effective local embedding role is enabled before touching the store. Preserve explicit embedder selection. |

## Standard Stack

The lockfile contains `name = "pyyaml"`, `version = "6.0.4"`. Declare the dependency directly in the project metadata and refresh the lock using the existing resolution. The project console entry is `mnv = "mnv.cli:main"`. [VERIFIED: uv.lock:1120-1122] [VERIFIED: pyproject.toml:16-17]

## Package Legitimacy Audit

The active change names “Dependency `pyyaml`”. The lock records a PyPI source. Registry verification and an independent package-legitimacy verdict were outside this local research pass. [VERIFIED: openspec/changes/add-providers-and-readers/tasks.md:5-9] [VERIFIED: uv.lock:1120-1122]

## Architecture Patterns

- Merge before validating provider-specific required fields so an override can complete a partial declaration. Validate original file keys too, including keys beneath a branch replaced by an override.
- Keep the explicit-file case distinct from an absent implicit default. Use the schema to recognize paths even when a field is absent from the file. Reject a list or mapping supplied as a scalar override.
- Separate configured role descriptions from effective ingest selection. The existing resolution is `selected = os.environ.get("MNV_EMBEDDER", "model2vec") if name is None else name`. Configuration inspection should describe the file/default roles even when the test process selects the hash embedder for ingest. [VERIFIED: src/mnv/embeddings.py:79-88]
- Document the interpretation of an omitted embed role in an explicit models mapping. Test separately from the no-file default. These cases have distinct wording in the canonical CFG-002 text. [CITED: openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-002-model-roles]

## Don't Hand-Roll

Use PyYAML's safe loader, standard argparse subcommands and pytest's environment isolation. Keep model imports, network clients and command execution out of the configuration reader.

## Common Pitfalls

- Exercise both quoted and unquoted `off`. PyYAML 6.0.4 resolves plain `off` to boolean false. Preserve the intended role token without globally treating all false-like scalars as role syntax. [VERIFIED: offline safe_load probe of the cached 6.0.4 distribution]
- For status-1 configuration errors, use the CLI’s existing domain-error pattern. Its ingest handler prints one line and executes `return 1`. Formatting a raw YAML parser exception could include the input line. Construct diagnostics from field paths and safe location metadata. [VERIFIED: src/mnv/cli.py:95-103]
- Store only environment variable names in configuration objects. Check presence by name during inspection. Avoid printing raw input, resolved configuration dictionaries or arbitrary invalid scalar values.

## Code Examples

Use the existing process-level assertion pattern, including `capture_output=True, text=True, check=False`, to inspect both streams independently. [VERIFIED: tests/test_cli_ingest.py:20-25]

## Validation Architecture

The existing pytest configuration says `addopts = "-m 'not model'"`. The autouse fixture calls `monkeypatch.setenv("MNV_EMBEDDER", "hash")`. Clear that variable inside tests intended to exercise ingest's configured role selection. [VERIFIED: pyproject.toml:33-36] [VERIFIED: tests/conftest.py:6-10]

| Requirement | Proposed automated coverage |
|---|---|
| CFG-001 | Vary CLI file, environment file and working directory independently. Cover typed override, unknown path in file and environment, malformed YAML, excluded environment names and README table drift. |
| CFG-002 | Exercise no-file output, partial role mappings, explicit off, an ingest invocation requiring a disabled role and explicit hash selection. Check status, both streams and absence of store side effects on failure. |
| CFG-003 | Run the console entry with a synthetic secret, then repeat with the variable removed. Check variable names, statuses, stdout, stderr, captured logs and any changed files. Include malformed input carrying a sentinel on the offending line. |

Suggested quick check after adding tests: `uv run pytest -k config`. Full gate: `uv run pytest` and `uv run ruff check .`. Use temporary directories, synthetic files and isolated environments.

## Security Domain

Focus on input validation and secret exposure. Validate YAML data types before dispatch, never instantiate objects from YAML tags, and keep variable values out of diagnostic objects. Exercise the existing offline model fixtures at the CLI boundary.

## Project Constraints (from AGENTS.md)

Use uv for installation, tests and lint. Keep behavior deterministic and ordinary tests offline. Preserve the pinned local model, use the hash embedder in ordinary tests, test every change and retain existing coverage. Limit implementation to the ticket. Use relative or home-relative paths and English in comments and PRs. User-visible page changes require PR media. Keep canonical requirements in OpenSpec, retain IDs and links, read the full deltas and use GSD for implementation. Archive only after merge. [CITED: AGENTS.md]

## Planning dispositions

- Task group 1 assigns a context update to `openspec/config.yaml`, while the repository says “GSD never edits `openspec/`.” 32-03 task 2 records a blocking execution dependency on the OpenSpec owner. The owner applies the context change and GSD verifies the branch diff and parsed field. Planning ownership is settled. [CITED: openspec/changes/add-providers-and-readers/tasks.md] [CITED: AGENTS.md]
- A read-only probe of cached PyYAML 6.0.4 returned boolean false for plain `off` and `false`, and string `off` for quoted `"off"`. 32-01 task 2 preserves the plain role token during parsing and tests both spellings. [VERIFIED: offline safe_load probe]
