# api Specification

## Purpose
Serve search results and meeting transcripts as JSON over HTTP for the local web app.

## Requirements

### Requirement: API-001 Search endpoint
The system SHALL serve `GET /api/search?q=<query>&k=<n>` that returns JSON with a list of results from the saved index, each with meeting id, meeting title, speaker, start time in seconds, `hh:mm:ss` time and snippet. A missing or empty `q` SHALL return HTTP 400. `mnv serve`, which serves this endpoint and the pages of WEB-001 to WEB-003 without access control, SHALL refuse a `--host` other than a loopback address with one error line and exit code 1.

#### Scenario: The API finds the billing discussion
- **WHEN** a client calls `GET /api/search?q=charged twice` on the sample index
- **THEN** the response is HTTP 200 and the first result has meeting id `2026-11-03-weekly-sync`

#### Scenario: Local only
- **WHEN** the user runs `mnv serve --host 0.0.0.0`
- **THEN** one error line says `mnv serve` is local only and points to `mnv server`, and the exit code is 1

### Requirement: API-002 Meeting endpoint
The system SHALL serve `GET /api/meetings/<id>` that returns the meeting title and all its utterances in order, each with speaker, start time and text. An unknown id SHALL return HTTP 404.

#### Scenario: An unknown meeting
- **WHEN** a client calls `GET /api/meetings/no-such-meeting`
- **THEN** the response is HTTP 404
