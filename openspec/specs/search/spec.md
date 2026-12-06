# search Specification

## Purpose
TBD - created by archiving change add-search-core. Update Purpose after archive.

## Requirements

### Requirement: SRCH-001 Command-line search with citations
The system SHALL provide a command `mnv search "<query>"` that loads the saved index and prints the best matching chunks, each with a citation of meeting id, speaker and start time as `hh:mm:ss`, and a short snippet. When nothing matches, it SHALL print a clear message and exit with code 0.

#### Scenario: A question about the outage
- **WHEN** the user runs `mnv search "database connections outage"` after indexing the sample data
- **THEN** the first result cites the meeting `2026-11-17-incident-retro`
