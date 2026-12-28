## ADDED Requirements

### Requirement: SEM-006 Cite the matching passage
A search result that covers several utterances (a window or a segment) SHALL cite the utterance in it whose vector is nearest to the query, ties to the earlier one: its speaker, its start time, its position and a snippet that begins with its text. This holds for `mnv find`, `mnv search`, the API, the pages and the MCP search tool. The ranking of the results SHALL stay as SEM-003 states, and `--json` SHALL keep the start time and speakers of the whole item in their own fields.

#### Scenario: Not the greeting
- **GIVEN** the sample data in one store with the default embedder
- **WHEN** the user runs `mnv find "charged twice"`
- **THEN** the first result cites Priya at `00:02:10` with a snippet that begins with `Billing bug`, and not the first utterance of the meeting

#### Scenario: The page opens the right place
- **WHEN** a user opens that result on the page
- **THEN** the meeting view shows the cited utterance marked and in view

#### Scenario: Measured
- **WHEN** the citation check runs on BEN-001 with cached default weights
- **THEN** the cited utterance lies in the relevant passage for at least 60% of the questions whose passage is in the window, and the number is recorded with the 33% of the first utterance in `docs/audit/ranking.md`
