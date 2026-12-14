# api Specification

## Purpose
Serve search results and meeting transcripts as JSON over HTTP for the local web app.

## Requirements

### Requirement: API-001 Search endpoint
The system SHALL serve `GET /api/search?q=<query>&k=<n>` that returns JSON with a list of results from the saved index, each with meeting id, meeting title, speaker, start time in seconds, `hh:mm:ss` time and snippet. A missing or empty `q` SHALL return HTTP 400.

#### Scenario: The API finds the billing discussion
- **WHEN** a client calls `GET /api/search?q=charged twice` on the sample index
- **THEN** the response is HTTP 200 and the first result has meeting id `2026-11-03-weekly-sync`

### Requirement: API-002 Meeting endpoint
The system SHALL serve `GET /api/meetings/<id>` that returns the meeting title and all its utterances in order, each with speaker, start time and text. An unknown id SHALL return HTTP 404.

#### Scenario: An unknown meeting
- **WHEN** a client calls `GET /api/meetings/no-such-meeting`
- **THEN** the response is HTTP 404
