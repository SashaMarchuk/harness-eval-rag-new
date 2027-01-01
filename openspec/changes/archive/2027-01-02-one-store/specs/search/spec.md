## MODIFIED Requirements

### Requirement: SRCH-001 Command-line search with citations
`mnv search "<query>"` SHALL search the store with the same ranking as `mnv find` over windows, and SHALL print the best matching chunks, each with meeting id and the citation of SEM-006: speaker, start time as `hh:mm:ss` and a short snippet. When nothing matches, it SHALL print a clear message and exit with code 0.

#### Scenario: A question about the outage
- **WHEN** the user runs `mnv search "database connections outage"` after indexing the sample data
- **THEN** the first result cites the meeting `2026-11-17-incident-retro`

#### Scenario: Same ranking as find
- **WHEN** `mnv search "status" --limit 5` and `mnv find "status" --limit 5` run on one store
- **THEN** both cite the same meetings and times in the same order
