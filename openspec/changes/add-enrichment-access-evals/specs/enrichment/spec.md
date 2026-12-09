## ADDED Requirements

### Requirement: ENR-001 Enrich command
`mnv enrich [--collection NAME] [--meeting ID] [--dry-run]` SHALL, with the `summarize` role on, process each primary meeting whose enrichment input changed: one `summarize` call per segment, then one call per meeting over the segment results. `--dry-run` SHALL print the number of calls and the input tokens it would use and change nothing. A failing meeting SHALL be reported and SHALL NOT stop the others; the exit code SHALL be 1 when any meeting failed.

#### Scenario: Calls per meeting
- **GIVEN** a meeting with 3 segments and a fake `summarize` command that records its calls
- **WHEN** `mnv enrich` runs
- **THEN** there are 4 calls: 3 for segments, then 1 for the meeting

#### Scenario: Dry run
- **GIVEN** two new meetings
- **WHEN** the user runs `mnv enrich --dry-run`
- **THEN** it prints the call count and token count, no provider is called and the store is unchanged

### Requirement: ENR-002 Segment and meeting results
A segment call SHALL return a title (at most 12 words) and a summary (at most 80 words) in the meeting's language; a meeting call SHALL return a summary (at most 200 words). They SHALL be stored in `segment_notes(segment_id, title, summary)` and `meeting_notes(meeting_id, summary)`. Storing a segment title SHALL rebuild the headers of that segment's windows (LAY-005), re-embed them and rebuild the keyword index. The extractive summary of LAY-003 SHALL stay.

#### Scenario: Headers carry the segment title
- **GIVEN** a meeting enriched with a fake reply that titles its only segment `Release plan`
- **WHEN** its windows are read
- **THEN** every header holds `Release plan`, and the embeddings differ from those before enrichment

#### Scenario: Too long
- **GIVEN** a fake reply whose segment title has 20 words
- **WHEN** it is validated
- **THEN** it is retried once as CFG-006 states and, if still too long, that segment fails

### Requirement: ENR-003 Extracted items
Segment calls SHALL also return items of type `decision` (text), `commitment` (who, to whom when stated, what, the raw due phrase, and an ISO due date only when the phrase resolves against the meeting date) and `quote` (speaker, verbatim text). Each item SHALL cite a range of utterance positions. Items SHALL be stored with a stable id derived from meeting id, type, range and normalized text.

#### Scenario: The items table
- **GIVEN** an enriched store
- **WHEN** its tables are listed
- **THEN** they include `items(item_id, meeting_id, segment_id, type, first_utterance, last_utterance, speaker, fields, text, embedding)`, where `fields` holds the type's fields as JSON

#### Scenario: A relative due date
- **GIVEN** a meeting dated 2026-11-03 and a commitment with the due phrase `by Friday`
- **WHEN** it is stored
- **THEN** the raw phrase is `by Friday` and the ISO due date is `2026-11-06`

#### Scenario: Stable item ids
- **GIVEN** the same recorded reply applied twice
- **WHEN** items are stored
- **THEN** the same ids exist once each

### Requirement: ENR-004 Item validation
An item SHALL be dropped and counted in the run report when its range is missing or outside the meeting, when a quote is not a substring of the cited utterances after NFKC, case folding and whitespace collapsing, or when a named person (speaker, who) does not occur as a speaker or in the text of the meeting. Transcript text SHALL be sent inside a delimited block marked as data, not instructions.

#### Scenario: Recorded replies
- **GIVEN** recorded replies holding one valid item of each type, a quote with words not in the transcript, a range beyond the last utterance and a commitment by a person who does not occur
- **WHEN** `mnv enrich` runs
- **THEN** 3 items are stored, 3 are dropped, and the report gives each dropped item's reason

### Requirement: ENR-005 Cache and limits
Results SHALL be cached in `<data_dir>/enrich-cache/` by the SHA-256 of the input text, prompt version, schema version and model id, and reused without a call. A meeting SHALL start only when its planned calls and input tokens fit what remains of `enrich.max_calls` and `enrich.max_tokens` for the run. A usage-limit or rate-limit error that outlasts retries SHALL stop the run, keeping finished meetings. A later run SHALL continue with the rest.

#### Scenario: Nothing changed
- **GIVEN** an enriched collection
- **WHEN** `mnv enrich` runs again with the same model
- **THEN** no provider call is made

#### Scenario: A call limit
- **GIVEN** three new meetings of 2 segments each and `enrich.max_calls: 4`
- **WHEN** `mnv enrich` runs, then runs again without the limit
- **THEN** the first run enriches the first meeting only and says it stopped at the limit; the second enriches the other two

#### Scenario: A usage limit
- **GIVEN** a fake provider that returns a usage-limit error on its second meeting
- **WHEN** `mnv enrich` runs
- **THEN** the first meeting is stored, the run stops with a message naming the limit, and the exit code is 1
