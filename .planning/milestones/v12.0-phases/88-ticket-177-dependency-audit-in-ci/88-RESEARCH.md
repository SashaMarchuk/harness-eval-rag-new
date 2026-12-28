# Phase 88 — Dependency audit research

## User Constraints

Use the ticket's milestone placement and operator review gate. Keep the live audit separate from offline testing. Refer to the OpenSpec change for the policy.

## Project Constraints (from AGENTS.md)

Use GSD and retain the canonical OpenSpec references. Add tests without skipping or weakening existing checks. Keep models offline, tracked paths portable, and comments in English. Limit changes to this ticket.

## Summary

Use a single CI job alongside the test matrix. Reuse the pinned checkout and uv setup. The existing matrix runs `uv sync --locked` and sets `PYTEST_ADDOPTS` per shard. [VERIFIED: .github/workflows/ci.yml:15-41]

## Architectural Responsibility Map

| Component | Owner | Role |
|---|---|---|
| Export | uv | Select the locked inputs |
| Advisory lookup | Scanner | Query the advisory service |
| Policy | Python script | Convert findings and local configuration into a process status |

<phase_requirements>

## Phase Requirements

| ID | Canonical reference | Research support |
|---|---|---|
| SEC-004 | openspec/changes/quality-and-security/specs/security/spec.md | Export, scanner adapter and offline policy fixtures |

</phase_requirements>

## Standard Stack

The proposal names `pip-audit` under dev dependencies. [VERIFIED: openspec/changes/quality-and-security/proposal.md:13-15] Use the existing `dev` group and include the `gdrive` extra in the export. [VERIFIED: pyproject.toml:25-36]

## Environment Availability

Local probes returned `uv 0.13.8` and `Python 3.15.2`. CI selects `python-version: "3.11"`. [VERIFIED: .github/workflows/ci.yml:31-33] The scanner was unavailable on PATH and in the project virtual environment. Check the selected release on Python 3.11 during execution.

## Package Legitimacy Audit

Registry checks deferred under the local-only research instruction. Verify the proposal's package against its official documentation and PyPI before adding it. Include the operator's manifest and lock review.

## Architecture Patterns

CI or local command → locked export → scanner → structured results → policy evaluation → exit status. Validate configuration independently of findings. Reject incomplete results and scanner failures.

## Code Examples

Suggested export using options listed by local `uv export --help` [VERIFIED: uv 0.13.8 CLI].

```sh
uv export --locked --all-extras --all-groups --no-emit-project --no-hashes --format requirements.txt
```

## Don't Hand-Roll

Use uv for dependency selection and Python's `tomllib` for parsing. Keep advisory discovery in the scanner.

## Common Pitfalls

Check marker-dependent pins against the selected interpreter. Confirm the scanner's JSON schema and exit codes before implementing its adapter. Keep scanner errors distinct from findings. [ASSUMED] The CLI supports a pinned requirements input with dependency resolution disabled.

## Validation Architecture

Use `pytest>=8` with the existing `testpaths = ["tests"]` configuration. [VERIFIED: pyproject.toml:31-48] Add offline fixtures for the SEC-004 rule and its named scenario. Inject the date and scanner output. Run the focused tests before the full suite and run the live audit separately.

## Security Domain

Apply input validation to the policy file and scanner output. Keep `contents: read` and `persist-credentials: false` in the new job. [VERIFIED: .github/workflows/ci.yml:8-30] Avoid shell interpolation of advisory data.

## Assumptions Log

Confirm the scanner's supported flags, error handling and output format against the selected release before implementation. No external lookup ran during planning.

## Sources

Local project files cited above and local uv help. Confidence is high for repository configuration and provisional for the scanner interface.
