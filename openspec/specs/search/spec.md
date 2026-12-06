# search Specification

## Purpose
TBD - created by archiving change add-search-core. Update Purpose after archive.

## Requirements

### Requirement: SRCH-001 Command-line search with citations
The system SHALL provide a command `mnv search "<query>"` that loads the saved index and prints the best matching chunks, each with a citation of meeting id, speaker and start time as `hh:mm:ss`, and a short snippet. When nothing matches, it SHALL print a clear message and exit with code 0.

#### Scenario: A question about the outage
- **WHEN** the user runs `mnv search "database connections outage"` after indexing the sample data
- **THEN** the first result cites the meeting `2026-11-17-incident-retro`

### Requirement: SRCH-002 Result limit for mnv search
The command `mnv search "<query>"` SHALL accept an optional `--limit N` and print at most `N` results. Without `--limit`, it SHALL print at most 5 results. `N` SHALL be a whole number from 1 to 20. For any other value, the command SHALL print a usage error to standard error, print no results and exit with a non-zero code.

#### Scenario: Only the best match
- **WHEN** the user runs `mnv search "the" --limit 1` after indexing the sample data
- **THEN** exactly one result is printed, and it is the first result that `mnv search "the"` prints

#### Scenario: No limit given
- **WHEN** the user runs `mnv search "<query>"` without `--limit`
- **THEN** at most 5 results are printed

#### Scenario: A limit out of range
- **WHEN** the user runs `mnv search "the" --limit 0` or `mnv search "the" --limit 21`
- **THEN** a usage error is printed to standard error, no results are printed and the exit code is not 0

#### Scenario: A limit that is not a whole number
- **WHEN** the user runs `mnv search "the" --limit abc` or `mnv search "the" --limit 2.5`
- **THEN** a usage error is printed to standard error, no results are printed and the exit code is not 0
