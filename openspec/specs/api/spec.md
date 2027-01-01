# api Specification

## Purpose
Serve search results and meeting transcripts as JSON over HTTP for the local web app.

## Requirements

### Requirement: API-001 Search endpoint
The system SHALL serve `GET /api/search?q=<query>&k=<n>` that returns JSON with the results of `mnv find` over windows, each with meeting id, title and the citation of SEM-006 (speaker, start time in seconds, `hh:mm:ss` time, snippet). A missing or empty `q` SHALL return HTTP 400. `mnv serve`, which serves this endpoint and the pages of WEB-001 to WEB-003 without access control, SHALL refuse a `--host` other than a loopback address with one error line and exit code 1.

#### Scenario: The API finds the billing discussion
- **WHEN** a client calls `GET /api/search?q=charged twice` on the sample index
- **THEN** the response is HTTP 200 and the first result has meeting id `2026-11-03-weekly-sync`

#### Scenario: Local only
- **WHEN** the user runs `mnv serve --host 0.0.0.0`
- **THEN** one error line says `mnv serve` is local only and points to `mnv server`, and the exit code is 1

#### Scenario: The page ranks like the command line
- **GIVEN** a store built from the sample data
- **WHEN** a client calls `GET /api/search?q=status page&k=5`
- **THEN** the results cite the same meetings and times, in the same order, as `mnv find "status page" --limit 5`

#### Scenario: Docx and Markdown meetings
- **GIVEN** a store holding a `.docx` meeting and a `.md` meeting
- **WHEN** a client searches for a phrase of each and opens the result
- **THEN** both are found, and `GET /api/meetings/<id>` returns their utterances

#### Scenario: Query length
- **WHEN** a client sends a query of 4,000 characters to `GET /api/search` or to the search page
- **THEN** it is searched
- **AND** at 4,001 characters the response is HTTP 400 with one sentence that names the limit, and no embedder, translator or store is used

### Requirement: API-002 Meeting endpoint
The system SHALL serve `GET /api/meetings/<id>` that returns the meeting title and all its utterances in order, each with speaker, start time and text. An unknown id SHALL return HTTP 404.

#### Scenario: An unknown meeting
- **WHEN** a client calls `GET /api/meetings/no-such-meeting`
- **THEN** the response is HTTP 404
