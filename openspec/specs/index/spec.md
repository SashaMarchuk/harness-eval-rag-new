# index Specification

## Purpose
Build and save a keyword (BM25) index of transcript chunks for later search.

## Requirements

### Requirement: IDX-001 Build and save a BM25 index
`mnv index <folder>` SHALL stay as another name for `mnv ingest <folder>` (STO-001) and SHALL print one line on standard error that names `mnv ingest`. No command SHALL write `index.json` or answer from it; when one is present, `mnv doctor` SHALL print one `info` line that says it can be deleted.

#### Scenario: The index is built from the sample data
- **WHEN** the user runs `mnv index data`
- **THEN** the store holds the 3 sample meetings, no `index.json` is written, and standard error names `mnv ingest`
