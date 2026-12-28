# store Specification

## Purpose
Keep locally generated transcript layers available for search and repeatable imports.

## Requirements

### Requirement: STO-001 Layer store and mnv ingest
The system SHALL provide `mnv ingest <path> [--store DIR] [--embedder NAME]`. `<path>` is one transcript file of an accepted type (SRC-002), or a folder whose top-level files of accepted types are all read. The command SHALL build the layers and save them in the DuckDB file `<DIR>/layers.duckdb` (default `DIR` is `index`) in one transaction, so a failure leaves the store as it was, and SHALL update the keyword table (SEM-002) in the same run. It SHALL NOT change any other file.

#### Scenario: Unsupported store format
- **GIVEN** a store with `format_version` other than `2`
- **WHEN** the system opens the store
- **THEN** the system SHALL refuse the store with one error line that says to rebuild it

#### Scenario: Store tables
- **GIVEN** a store made by `mnv ingest`, with `D` the embedder dimension
- **WHEN** its tables are listed
- **THEN** they include `store_info(key, value)` with the keys `format_version` (`2`), `embedder`, `dimension`, `query_prefix` and `document_prefix`; `meetings(meeting_id, title, date, participants, duration_seconds, summary, metadata, segment_ids, source_file, source_sha256, duplicate_of, embedding FLOAT[D])`; `segments(segment_id, meeting_id, position, start_seconds, last_start_seconds, speakers, window_ids, utterance_ids, text, embedding FLOAT[D])`; `windows(window_id, meeting_id, segment_id, position, first_utterance, last_utterance, start_seconds, speakers, header, text, embedding FLOAT[D])`; `utterances(utterance_id, meeting_id, segment_id, window_ids, position, speaker, start_seconds, end_seconds, source_line, text, embedding FLOAT[D])`; `terms(item_type, item_id, term, tf)`; time, date and speaker columns accept null
- **AND** The store SHALL record language.mode in store_info. In English mode each utterance SHALL store English text in text, the original in text_original and the assigned language in language. The keyword index SHALL include both texts. Multilingual mode stores the original in text without the two extra columns.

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
- **WHEN** the user runs `mnv ingest` on a path that does not exist, a folder with no transcripts, `README.md` (not an accepted type), or a transcript with no utterances
- **THEN** one error line is printed on standard error, the exit code is 1 and the store is unchanged (or not created)

#### Scenario: An old store
- **GIVEN** a store whose `format_version` is `1`
- **WHEN** the user runs `mnv ingest data`
- **THEN** one error line says to delete and rebuild the store, the exit code is 1 and the store is unchanged

### Requirement: STO-002 Re-ingest is idempotent
`mnv ingest` and `mnv build` SHALL key every meeting by its meeting id and the SHA-256 of its file. An unchanged file SHALL leave the meeting's rows untouched and print `<meeting_id>: unchanged`. A changed file SHALL replace all rows of that meeting, including rows that later milestones attach to it, and leave other meetings untouched.

#### Scenario: Embedder mismatch on ingest or build
- **GIVEN** a configured embedder that differs from the store's `store_info`
- **WHEN** the user runs `mnv ingest` or `mnv build`
- **THEN** the command SHALL change nothing and exit with code 1 before loading any model
- **AND** for `openai`, the command SHALL compare `openai:<model>` and the prefixes before any provider call

#### Scenario: Query embedder selection
- **GIVEN** a store built with `hash` or `model2vec`
- **WHEN** a query runs
- **THEN** it SHALL use that embedder whatever the configuration says

#### Scenario: Query on an incompatible openai store
- **GIVEN** an `openai` store where the configured `embed` role's model or prefixes differ from the store's
- **WHEN** a query runs
- **THEN** the system SHALL refuse the query

#### Scenario: Ingesting twice
- **GIVEN** the `hash` embedder and a store built by `mnv ingest data`
- **WHEN** the user runs `mnv ingest data` again
- **THEN** every meeting line says `unchanged`, the row counts are the same, and every id, text and embedding is the same as after the first run

#### Scenario: A changed transcript
- **GIVEN** a store built from a copy of `data/` with the `hash` embedder
- **WHEN** one utterance line is removed from the copy of the product review and `mnv ingest` runs on the copy again
- **THEN** the product review has 8 utterances, no row of it is left from the first run, and the rows of the other two meetings are unchanged

#### Scenario: A different embedder
- **GIVEN** a store built with the `hash` embedder
- **WHEN** the user runs `mnv ingest data --embedder model2vec`
- **THEN** the exit code is 1, one error line names `hash-256-v1` and the model2vec embedder and says to delete the store to rebuild, the store is unchanged, and no model is loaded (the test runs offline)

#### Scenario: A different prefix
- **GIVEN** a store built with an `openai` embedder and `document_prefix: "passage: "`
- **WHEN** the configuration changes the prefix and `mnv ingest` runs with it
- **THEN** the exit code is 1, one error line names the prefix, and the store is unchanged

#### Scenario: Query on an openai store
- **GIVEN** a store built with an `openai` embedder for model `m1`, and a configuration whose `embed` role names model `m2`
- **WHEN** the user runs `mnv find "x" --store <that store>`
- **THEN** one error line names both models, no provider call is made, and the exit code is 1
