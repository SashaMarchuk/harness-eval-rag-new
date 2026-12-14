# index Specification

## Purpose
Build and save a keyword (BM25) index of transcript chunks for later search.

## Requirements

### Requirement: IDX-001 Build and save a BM25 index
The system SHALL provide a command `mnv index <folder>` that reads every `.txt` and `.vtt` transcript in the folder, chunks it, builds a BM25 index over the chunks and saves it to a local folder (default `index/`). Building twice from the same files SHALL give the same ranking.

#### Scenario: The index is built from the sample data
- **WHEN** the user runs `mnv index data`
- **THEN** an index is saved and reports the number of meetings and chunks it holds
