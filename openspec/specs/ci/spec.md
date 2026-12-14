# ci Specification

## Purpose
Run lint and the test suite automatically on every push and pull request.

## Requirements

### Requirement: CI-001 Lint and tests on every push and pull request
The repository SHALL run `ruff check` and `pytest` in GitHub Actions on every push to `main` and on every pull request, and the run SHALL fail when either command fails.

#### Scenario: A pull request with a failing test
- **WHEN** a pull request contains a test that fails
- **THEN** the CI run for that pull request fails
