# store Specification

## Purpose
Keep locally generated transcript layers available for search and repeatable imports.

## Requirements

### Requirement: STO-001 Layer store and mnv ingest
The system SHALL provide `mnv ingest <path>... [--store DIR] [--embedder NAME]`. A `<path>` is a transcript file of an accepted type (SRC-002) or a folder, read with its subfolders. The command SHALL save the layers in `<DIR>/layers.duckdb` (default `DIR`: STO-003) in one transaction, so a failure leaves the store as it was, and SHALL update the keyword table (SEM-002) in the same run.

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
- **GIVEN** the `hash` embedder, no store, and `index_dir: index` in the configuration
- **WHEN** the user runs `mnv ingest data`
- **THEN** it prints one line `<meeting_id>: <u> utterances, <w> windows, <s> segments` per meeting in file-name order, then `saved: index/layers.duckdb`; the exit code is 0; the store has 3 meetings and 28 utterances; every utterance's `segment_id` names a segment of the same meeting

#### Scenario: One transcript is ingested
- **GIVEN** the `hash` embedder and no store
- **WHEN** the user runs `mnv ingest data/2026-11-10-product-review.txt`
- **THEN** the store has 1 meeting with id `2026-11-10-product-review` and 9 utterances

#### Scenario: The BM25 index is not touched
- **GIVEN** an `index/index.json` left by an earlier version
- **WHEN** the user runs `mnv ingest data --embedder hash --store index`
- **THEN** `index/index.json` has the same bytes as before

#### Scenario: Bad input
- **WHEN** the user runs `mnv ingest` on a path that does not exist, a folder with no transcripts, `README.md` (not an accepted type), or a transcript with no utterances
- **THEN** one error line is printed on standard error, the exit code is 1 and the store is unchanged (or not created)

#### Scenario: An old store
- **GIVEN** a store whose `format_version` is `1`
- **WHEN** the user runs `mnv ingest data`
- **THEN** one error line says to delete and rebuild the store, the exit code is 1 and the store is unchanged

#### Scenario: Subfolders and same names
- **GIVEN** a folder holding `a/standup.txt` and `b/standup.txt` with different text
- **WHEN** the user ingests the folder
- **THEN** the store has two meetings with different ids, and running it again prints `unchanged` for both

### Requirement: STO-002 Re-ingest is idempotent
`mnv ingest` and `mnv build` SHALL key every meeting by its meeting id and the SHA-256 of its file. An unchanged file SHALL leave the meeting's rows untouched, except that a missing path hash is added, and print `<meeting_id>: unchanged`. A changed file SHALL replace all rows of that meeting, including rows that later milestones attach to it, and leave other meetings untouched.

#### Scenario: Old row without a path
- **GIVEN** a meeting stored by an earlier version, without its path, and a file of the same name with other content
- **WHEN** `mnv ingest` runs on the file's folder
- **THEN** the stored meeting is unchanged, the file is stored as a new meeting, and one line on standard error names both ids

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

#### Scenario: An import beside an open reader
- **GIVEN** another process that holds a read-only connection to the store
- **WHEN** the user runs `mnv ingest` on a changed transcript
- **THEN** the exit code is 0, the open connection still reads the old store, and a new connection reads the new one

#### Scenario: A changed transcript
- **GIVEN** a store built from a copy of `data/` with the `hash` embedder
- **WHEN** one utterance line is removed from the copy of the product review and `mnv ingest` runs on the copy again
- **THEN** the product review has 8 utterances, no row of it is left from the first run, and the rows of the other two meetings are unchanged

#### Scenario: A different embedder
- **GIVEN** a store built with the `hash` embedder
- **WHEN** the user runs `mnv ingest data --embedder model2vec`
- **THEN** the exit code is 1, one error line names `hash-256-v1` and the model2vec embedder and names `mnv rebuild`, the store is unchanged, and no model is loaded (the test runs offline)

#### Scenario: A different prefix
- **GIVEN** a store built with an `openai` embedder and `document_prefix: "passage: "`
- **WHEN** the configuration changes the prefix and `mnv ingest` runs with it
- **THEN** the exit code is 1, one error line names the prefix, and the store is unchanged

#### Scenario: Query on an openai store
- **GIVEN** a store built with an `openai` embedder for model `m1`, and a configuration whose `embed` role names model `m2`
- **WHEN** the user runs `mnv find "x" --store <that store>`
- **THEN** one error line names both models, no provider call is made, and the exit code is 1

### Requirement: STO-003 Default store location
Every command that opens a store SHALL choose it in this order: the command's option, `index_dir` in the configuration, an existing `index/layers.duckdb` in the current folder, then the user's data folder. The data folder SHALL be `MNV_HOME` when set, else `~/Library/Application Support/mnv` on macOS, `%LOCALAPPDATA%\mnv` on Windows, and `$XDG_DATA_HOME/mnv` or `~/.local/share/mnv` elsewhere. A new data folder SHALL be readable only by its owner where the system supports it.

#### Scenario: Another folder
- **GIVEN** no configuration, no `index` folder, and `MNV_HOME` set to a temporary folder
- **WHEN** the user runs `mnv ingest` in one folder and `mnv find` in another
- **THEN** the second command searches the meetings of the first

#### Scenario: An existing project store
- **GIVEN** `index/layers.duckdb` in the current folder and no configuration
- **WHEN** the user runs `mnv find "status"`
- **THEN** that store is searched, and no data folder is created

### Requirement: STO-004 Remove a meeting for good
`mnv remove <meeting_id> [--store DIR | --collection NAME] --yes` SHALL delete every row derived from the meeting, its cached source copy, its cached translations and its cached summaries and extracted items, and SHALL rewrite the store file and compact the manifest database so that no deleted text, title or file name stays in them. Without `--yes` it SHALL print what it would delete, change nothing and exit 1. It SHALL NOT touch the user's own source file, and SHALL say so.

#### Scenario: No bytes left
- **GIVEN** a synced, built and enriched meeting that alone contains the word `zanzibarquartz`, in its text and in its title, with a cached translation
- **WHEN** the user runs `mnv remove` with `--yes` for it
- **THEN** no file under the data folder, the cache or the store folder contains `zanzibarquartz`, a full read of every table finds no row with it, and every other meeting is unchanged except for a cleared duplicate link

#### Scenario: It does not come back
- **GIVEN** a removed meeting whose source file still exists
- **WHEN** `mnv sync`, `mnv build` or `mnv ingest` on its folder runs
- **THEN** the file is reported as `removed` and is not stored; `mnv ingest` with that file named directly stores it again

#### Scenario: Interrupted removal
- **GIVEN** a removal stopped before it ends
- **WHEN** the store is opened again
- **THEN** it opens with either all of the meeting or none of it

#### Scenario: A user's file in a cache folder
- **GIVEN** a transcript of the user inside `.translations`
- **WHEN** the user runs `mnv ingest` on it, and later removes another meeting
- **THEN** ingest refuses it with one error line and exit code 1, and after the removal the file is still there and the output names it

#### Scenario: Removal from one store
- **GIVEN** a synced meeting stored in two collections
- **WHEN** it is removed with `--store` for one of them
- **THEN** that store holds nothing of it and `mnv build` does not store it there again, the other collection is unchanged, and the output names it

#### Scenario: Success is checked
- **GIVEN** a cached copy of the meeting that cannot be deleted
- **WHEN** `mnv remove` runs with `--yes`
- **THEN** it names what remains and exits 1

### Requirement: STO-005 Rebuild in place
`mnv rebuild [--store DIR | --collection NAME]` SHALL create the store again with the configured embedder and the current format from the utterances already stored, without the source files, in the configured `language.mode`, and SHALL replace the old store only after the new one is complete. Summaries, extracted items, duplicate links and translations SHALL be kept. Errors about a different embedder, prefix or language mode SHALL name this command.

#### Scenario: A new embedder
- **GIVEN** a store built with `hash`, its source files deleted, and a configuration naming another embedder
- **WHEN** the user runs `mnv rebuild`
- **THEN** the meetings, utterances, summaries and extracted items are the same as before, and the store names the new embedder

#### Scenario: Another language mode
- **GIVEN** a multilingual store with a Spanish meeting, its source files deleted, and `language.mode: english` set
- **WHEN** the user runs `mnv rebuild` with a recorded translation
- **THEN** the store is in english mode with the Spanish originals and their English text; a rebuild back to `multilingual` gives the original texts again

#### Scenario: No embedder configured
- **GIVEN** a store and a configuration that names no embedder
- **WHEN** the user runs `mnv rebuild`
- **THEN** the store SHALL keep its embedder, except that a change of the language mode replaces the default embedder of the old mode by the default of the new mode

#### Scenario: Interrupted rebuild
- **GIVEN** a rebuild stopped before it ends
- **WHEN** the user runs `mnv find`
- **THEN** the old store answers as before
