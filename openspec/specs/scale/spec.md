# scale Specification

## Purpose
Define synthetic workloads, scale measurements and public benchmark checks.

## Requirements

### Requirement: QLT-001 Synthetic meeting generator
`uv run python bench/generate.py --meetings N --seed S --out DIR` SHALL write N synthetic meetings in the supported formats, several languages and realistic lengths, deterministically for the same arguments, with no network.

#### Scenario: Deterministic
- **WHEN** the generator runs twice with the same arguments
- **THEN** the two output folders are byte-identical

### Requirement: QLT-002 Load and size floors
The repository SHALL record, in `docs/audit/scale.json`, ingest time, `mnv find` p50 and p95 over 100 queries, peak resident memory and store size at 1,000 and 10,000 generated meetings, with machine, versions and date. CI SHALL run the 1,000-meeting case with the `hash` embedder and fail beyond the floors set by design D3.

#### Scenario: CI floor
- **WHEN** the CI scale job runs at 1,000 meetings
- **THEN** it fails when ingest time exceeds 1.5 times, or memory or store size exceeds 1.2 times, the recorded values for the same runner; find times are divided by the time of a fixed reference work in the same job, and it fails when the median ratio exceeds 1.1 times or the p95 ratio 1.5 times the recorded ratio

#### Scenario: Incremental re-ingest
- **GIVEN** an ingested set of 1,000 meetings where 10 files changed
- **WHEN** ingest runs again
- **THEN** only the 10 changed meetings are re-processed, which the output counts show

### Requirement: QLT-003 Public benchmark
`uv run python bench/qmsum.py [--out DIR]` SHALL download QMSum at a pinned commit, check each file's SHA-256, convert the specific queries to the EVAL-003 gold format, print the attribution of the repository and of the AMI and ICSI corpora, and run retrieval evaluation. A scheduled weekly CI job SHALL run it with the `hash` embedder and fail when `recall@10` drops more than 0.02 below the value recorded in `docs/audit/qmsum.json`.

#### Scenario: Checksum mismatch
- **GIVEN** a downloaded file whose SHA-256 differs from the pinned one
- **WHEN** the script runs
- **THEN** it exits 2 with one line naming the file and converts nothing

#### Scenario: Mapping
- **GIVEN** a QMSum query whose `relevant_text_span` is `[["3", "7"]]`
- **WHEN** it is converted
- **THEN** its gold row has one relevant range with utterance positions 3 to 7 of that meeting
