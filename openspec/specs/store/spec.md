# store Specification

## Purpose
Keep locally generated transcript layers available for search and repeatable imports.

## Requirements

### Requirement: STO-001 Layer store and mnv ingest
The system SHALL provide `mnv ingest <path> [--store DIR] [--embedder NAME]`. `<path>` is one `.txt` or `.vtt` file, or a folder whose top-level transcripts are all read. The command SHALL build the three layers and save them in the DuckDB file `<DIR>/layers.duckdb` (default `DIR` is `index`) in one transaction, so a failure leaves the store as it was. It SHALL NOT change any other file.

#### Scenario: Store tables
- **GIVEN** a store made by `mnv ingest`, with `D` the embedder dimension
- **WHEN** its tables are listed
- **THEN** they are `store_info(key, value)` with the keys `format_version` (`1`), `embedder` and `dimension`; `meetings(meeting_id, title, date, participants, duration_seconds, summary, segment_ids, source_file, source_sha256, embedding FLOAT[D])`; `segments(segment_id, meeting_id, position, start_seconds, last_start_seconds, speakers, utterance_ids, text, embedding FLOAT[D])`; `utterances(utterance_id, meeting_id, segment_id, position, speaker, start_seconds, text, embedding FLOAT[D])`

#### Scenario: The sample data is ingested
- **GIVEN** the `hash` embedder and no store
- **WHEN** the user runs `mnv ingest data`
- **THEN** it prints one line `<meeting_id>: <u> utterances, <s> segments` per meeting in file-name order, then `saved: index/layers.duckdb`; the exit code is 0; the store has 3 meetings and 28 utterances; every utterance's `segment_id` names a segment of the same meeting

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

### Requirement: STO-002 Re-ingest is idempotent
`mnv ingest` SHALL key every meeting by its meeting id and the SHA-256 of its file. An unchanged file SHALL leave the meeting's rows untouched and print `<meeting_id>: unchanged`. A changed file SHALL replace all rows of that meeting and leave other meetings untouched. When the chosen embedder's name differs from the store's `embedder`, the command SHALL change nothing and exit with code 1, before it loads any model.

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
