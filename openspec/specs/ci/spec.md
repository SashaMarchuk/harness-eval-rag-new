# ci Specification

## Purpose
Run lint and the test suite automatically on every push and pull request.

## Requirements

### Requirement: CI-001 Lint and tests on every push and pull request
The repository SHALL run `ruff check` and `pytest` in GitHub Actions on every push to `main` and on every pull request, and the run SHALL fail when either command fails.

#### Scenario: A pull request with a failing test
- **WHEN** a pull request contains a test that fails
- **THEN** the CI run for that pull request fails

### Requirement: CI-002 Clean install on three systems
CI SHALL build the wheel and, on GitHub-hosted Linux, macOS and Windows, install it as a tool into an empty environment, then run the demo, ingest a folder and find a phrase from another folder with the `hash` embedder and no network after the install. The job SHALL fail when a command fails or when the time from the start of the install to the first hit is over 180 seconds.

#### Scenario: A second import beside an open reader
- **GIVEN** the store of the first import, held open by another process
- **WHEN** the job imports a changed folder
- **THEN** the import succeeds on all three systems, the open process still reads the old rows and a new search finds the new text

#### Scenario: A path that works on one system only
- **WHEN** a change writes a file name that Windows does not accept
- **THEN** the Windows job fails
