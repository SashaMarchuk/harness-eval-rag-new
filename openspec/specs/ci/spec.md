# ci Specification

## Purpose
TBD - created by archiving change add-search-core. Update Purpose after archive.

## Requirements

### Requirement: CI-001 Lint and tests on every push and pull request
The repository SHALL run `ruff check` and `pytest` in GitHub Actions on every push to `main` and on every pull request, and the run SHALL fail when either command fails.

#### Scenario: A pull request with a failing test
- **WHEN** a pull request contains a test that fails
- **THEN** the CI run for that pull request fails
