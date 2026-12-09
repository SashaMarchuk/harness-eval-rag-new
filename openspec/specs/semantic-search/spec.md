# semantic-search Specification

## Purpose
Help users find relevant transcript passages and meetings when the query uses different words.

## Requirements

### Requirement: SEM-001 Semantic search across layers
The system SHALL provide `mnv semantic "<query>" [--layer utterance|segment|meeting|all] [--limit N] [--store DIR]`. It SHALL embed the query with the embedder named in the store's `store_info`, score each item of the chosen layers by the dot product with the query vector, and print the best `N` items, ties ordered by id. Defaults: layer `all`, `N` 5. `N` SHALL be a whole number from 1 to 20.

#### Scenario: Result lines
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** `mnv semantic` prints results
- **THEN** each line shows the rank, the layer, the id, the score with 3 decimals, the time as `hh:mm:ss` (`00:00:00` for a meeting), the speaker (utterance), the speakers (segment) or the title (meeting), and the first 160 characters of the text

#### Scenario: A question finds the batch job line
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** the user runs `mnv semantic "batch job opened a connection per row" --layer utterance --limit 1`
- **THEN** exactly one result is printed, with id `2026-11-17-incident-retro#u0002`

#### Scenario: Meetings only
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** the user runs `mnv semantic "status page" --layer meeting`
- **THEN** 3 results are printed, every one is a meeting id, and the first is `2026-11-17-incident-retro`

#### Scenario: The store's embedder is used
- **GIVEN** a store built with the `hash` embedder and `MNV_EMBEDDER=model2vec` in the environment
- **WHEN** the user runs `mnv semantic "billing"`
- **THEN** the query is embedded with `hash-256-v1` and no model is loaded

#### Scenario: No store
- **GIVEN** no `index/layers.duckdb`
- **WHEN** the user runs `mnv semantic "billing"`
- **THEN** one error line tells the user to run `mnv ingest` first and the exit code is 1

#### Scenario: Bad arguments
- **WHEN** the user runs `mnv semantic "billing" --limit 0`, `--limit 21`, `--limit abc`, `--layer words`, or `mnv semantic "  "`
- **THEN** a usage error is printed to standard error, no results are printed and the exit code is not 0
