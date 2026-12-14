# web Specification

## Purpose
Let a user search meetings in a browser and open a meeting at the cited moment.

## Requirements

### Requirement: WEB-001 Search page
The system SHALL serve an HTML page at `/` with a search box. Submitting a query SHALL show the results with meeting title, speaker, time and snippet, or a clear message when nothing matches.

#### Scenario: A search from the page
- **WHEN** a user types `status page` on the search page and submits
- **THEN** the page lists a result from the incident retro with speaker and time

### Requirement: WEB-002 Meeting view page
The system SHALL serve an HTML page at `/meetings/<id>` that shows the meeting title and every utterance with speaker and time, in order.

#### Scenario: A meeting is opened
- **WHEN** a user opens `/meetings/2026-11-10-product-review`
- **THEN** the page shows the title and every utterance of that meeting with speaker and time

### Requirement: WEB-003 Results open the meeting at the cited time
Each result on the search page SHALL link to the meeting view at the cited utterance, and the meeting view SHALL scroll to that utterance and highlight it.

#### Scenario: A result is opened
- **WHEN** a user clicks a result cited at `00:01:02` of the weekly sync
- **THEN** the meeting view opens with the utterance at `00:01:02` highlighted and in view
