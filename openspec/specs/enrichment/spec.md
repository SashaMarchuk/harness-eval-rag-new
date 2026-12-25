# enrichment Specification

## Purpose
Help readers find summaries, decisions, commitments and quotations grounded in meeting transcripts.

## Requirements

### Requirement: ENR-001 Enrich command
`mnv enrich [--collection NAME] [--meeting ID] [--dry-run] [--prune]` SHALL, with the `summarize` role on, process each primary meeting whose enrichment input changed: one `summarize` call per segment, then one call per meeting over the segment results. `--dry-run` SHALL print the planned calls and input tokens and change nothing. It SHALL take the build lock and write stores as COL-006 states. A failing meeting SHALL NOT stop the others and SHALL make the exit code 1.

#### Scenario: Role off
- **GIVEN** the `summarize` role is `off`
- **WHEN** the user runs `mnv enrich`
- **THEN** one error line names `summarize` and `mnv enrich`, and the exit code is 1

#### Scenario: During a build
- **GIVEN** a running `mnv build`
- **WHEN** `mnv enrich` starts
- **THEN** it prints one line saying a build is running and exits 1, changing nothing

#### Scenario: Prompt lines
- **WHEN** a segment prompt is built
- **THEN** its transcript part is one line `[<utterance position>] <speaker or ->: <text>` per utterance, inside the data block

#### Scenario: Calls per meeting
- **GIVEN** a meeting with 3 segments and a fake `summarize` command that records its calls
- **WHEN** `mnv enrich` runs
- **THEN** there are 4 calls: 3 for segments, then 1 for the meeting

#### Scenario: Dry run
- **GIVEN** two new meetings
- **WHEN** the user runs `mnv enrich --dry-run`
- **THEN** it prints the call count and token count, no provider is called and the store is unchanged; planned tokens are the token count (LAY-004) of each segment prompt plus 92 per segment for the meeting call

#### Scenario: A segment fails validation twice
- **WHEN** a segment reply still fails JSON parsing, schema validation, or the ENR-002 result checks after the CFG-006 retry
- **THEN** the run reports the failure and skips that meeting's summary
- **AND** publication is atomic per meeting under COL-006: readers retain the previous published meeting, or the unenriched meeting on its first run
- **AND** the run continues with later meetings and exits 1; ENR-005 governs reuse of replies from the unpublished meeting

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
Segment calls SHALL also return items of type `decision` (text), `commitment` (who, to whom when stated, what, the due phrase and an ISO due date or null; the prompt holds the meeting date) and `quote` (speaker, verbatim text). Each item SHALL cite a range of utterance positions. Items SHALL be stored with a stable id derived from meeting id, type, range and normalized text.

#### Scenario: The items table
- **GIVEN** an enriched store
- **WHEN** its tables are listed
- **THEN** they include `items(item_id, meeting_id, segment_id, type, first_utterance, last_utterance, speaker, fields, text, embedding)`, where `fields` holds the type's fields as JSON

#### Scenario: Due dates are checked
- **GIVEN** a meeting dated 2026-11-03 and recorded commitments with `due_phrase: "by Friday"` and `due_date` `2026-11-06`, `2026-10-01` and `next week`
- **WHEN** they are stored
- **THEN** the due dates are `2026-11-06`, null and null (before the meeting, or not a date), and every due phrase is kept

#### Scenario: Stable item ids
- **GIVEN** the same recorded reply applied twice
- **WHEN** items are stored
- **THEN** the same ids exist once each

### Requirement: ENR-004 Item validation
An item SHALL be dropped and counted in the run report when its range is missing or outside the meeting, when a quote is not a substring of the cited utterances after NFKC, case folding and whitespace collapsing, or when a named person (speaker, who) does not occur as a speaker or in the text of the meeting. Transcript text SHALL be sent inside a delimited block marked as data, not instructions.

#### Scenario: Recorded replies
- **GIVEN** recorded replies holding one valid item of each type, a quote with words not in the transcript, a range beyond the last utterance and a commitment by a person who does not occur
- **WHEN** `mnv enrich` runs
- **THEN** 3 items are stored, 3 are dropped, and the report gives each dropped item's reason; rejecting an item preserves its valid siblings

### Requirement: ENR-005 Cache and limits
Results SHALL be cached in `<data_dir>/enrich-cache/` by the SHA-256 of the input text, prompt version, schema version and model id, and reused without a call. A meeting SHALL start only when its planned calls and input tokens fit what remains of `enrich.max_calls` and `enrich.max_tokens` (default unlimited) for the run. A limit error (HTTP 429 after the last retry, HTTP 402, or a `command` exit code 75) SHALL stop the run, keeping finished meetings. A later run SHALL continue with the rest.

#### Scenario: Nothing changed
- **GIVEN** an enriched collection
- **WHEN** `mnv enrich` runs again with the same model
- **THEN** no provider call is made

#### Scenario: A call limit
- **GIVEN** three new meetings of 2 segments each and `enrich.max_calls: 4`
- **WHEN** `mnv enrich` runs, then runs again without the limit
- **THEN** the first run enriches the first meeting only and says it stopped at the limit; the second enriches the other two

#### Scenario: Pruning
- **GIVEN** a cache entry whose input text belongs to no stored meeting
- **WHEN** `mnv enrich --prune` runs
- **THEN** that entry is deleted, the others stay, and no provider call is made

#### Scenario: A usage limit
- **GIVEN** a fake command that exits with code 75 on its second meeting
- **WHEN** `mnv enrich` runs
- **THEN** the first meeting is stored, the run stops with a message naming the limit, and the exit code is 1

#### Scenario: Reusing validated work from an unpublished meeting
- **WHEN** a meeting fails before publication
- **THEN** validated replies may be cached and reused on a later run; invalid replies never enter the cache

#### Scenario: Estimating a partly cached meeting
- **WHEN** the run considers the next meeting in order for admission
- **THEN** it estimates only uncached work under ENR-001; a cache hit adds zero calls and zero input tokens
- **AND** when the meeting summary needs a call, its input estimate includes every segment, including cached segments

#### Scenario: Charging a summarize attempt
- **WHEN** the run is about to send any summarize attempt, including a CFG-004 transport retry or a CFG-006 format fallback or validation retry
- **THEN** it checks both remaining caps before sending and charges one call and that attempt's input tokens for each attempt sent

#### Scenario: Stopping at a configured cap
- **WHEN** admitting the next meeting or sending the next attempt would exceed either configured cap
- **THEN** the run names the cap and stops there, preserving completed meetings and leaving the current meeting intact
- **AND** later meetings wait until another run, even if they would fit the remaining budget
- **AND** the exit code is 0 for a configured cap alone and 1 if an earlier meeting failed

#### Scenario: Provider usage limit
- **WHEN** the provider returns HTTP 429 after the last retry, HTTP 402, or command exit 75
- **THEN** the run stops with exit code 1 and keeps finished meetings

#### Scenario: Command model identity
- **WHEN** enrichment computes the cache model identity for a CFG-007 command provider
- **THEN** it uses the configured argv before placeholder expansion, so temporary schema and output paths do not change the identity
- **AND** an operator can signal a model change by changing a model argument or versioning the wrapper path, without a new configuration key or a model probe
- **AND** the operator guide gives an example, such as changing `summarize-v1` to `summarize-v2` with the same arguments
