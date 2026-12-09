## MODIFIED Requirements

### Requirement: STO-001 Layer store and mnv ingest
The system SHALL provide `mnv ingest <path> [--store DIR] [--embedder NAME]`. `<path>` is one transcript file in a format of SRC-002, or a folder whose top-level transcripts are all read. The command SHALL build the layers and save them in the DuckDB file `<DIR>/layers.duckdb` (default `DIR` is `index`) in one transaction, so a failure leaves the store as it was, and SHALL rebuild the store's full-text index (SEM-002) in the same run. It SHALL NOT change any other file. A store with `format_version` other than `2` SHALL be refused with one error line that says to rebuild it.

#### Scenario: Store tables
- **GIVEN** a store made by `mnv ingest`, with `D` the embedder dimension
- **WHEN** its tables are listed
- **THEN** they include `store_info(key, value)` with the keys `format_version` (`2`), `embedder`, `dimension`, `query_prefix` and `document_prefix`; `meetings(meeting_id, title, date, participants, duration_seconds, summary, segment_ids, source_file, source_sha256, duplicate_of, embedding FLOAT[D])`; `segments(segment_id, meeting_id, position, start_seconds, last_start_seconds, speakers, window_ids, utterance_ids, text, embedding FLOAT[D])`; `windows(window_id, meeting_id, segment_id, position, first_utterance, last_utterance, start_seconds, speakers, header, text, embedding FLOAT[D])`; `utterances(utterance_id, meeting_id, segment_id, window_ids, position, speaker, start_seconds, end_seconds, source_line, text, embedding FLOAT[D])`; time and speaker columns accept null

#### Scenario: The sample data is ingested
- **GIVEN** the `hash` embedder and no store
- **WHEN** the user runs `mnv ingest data`
- **THEN** it prints one line `<meeting_id>: <u> utterances, <w> windows, <s> segments` per meeting in file-name order, then `saved: index/layers.duckdb`; the exit code is 0; the store has 3 meetings and 28 utterances; every utterance's `segment_id` names a segment of the same meeting

#### Scenario: One transcript is ingested
- **GIVEN** the `hash` embedder and no store
- **WHEN** the user runs `mnv ingest data/2026-11-10-product-review.txt`
- **THEN** the store has 1 meeting with id `2026-11-10-product-review` and 9 utterances

#### Scenario: The BM25 index is not touched
- **GIVEN** an `index/index.json` built by `mnv index data`
- **WHEN** the user runs `mnv ingest data --embedder hash`
- **THEN** `index/index.json` has the same bytes as before

#### Scenario: Bad input
- **WHEN** the user runs `mnv ingest` on a path that does not exist, a folder with no transcripts, `README.md`, or a transcript with no utterances
- **THEN** one error line is printed on standard error, the exit code is 1 and the store is unchanged (or not created)

#### Scenario: An old store
- **GIVEN** a store whose `format_version` is `1`
- **WHEN** the user runs `mnv ingest data`
- **THEN** one error line says to delete and rebuild the store, the exit code is 1 and the store is unchanged
