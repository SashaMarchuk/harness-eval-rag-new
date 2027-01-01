## MODIFIED Requirements

### Requirement: QLT-002 Load and size floors
The repository SHALL record, in `docs/audit/scale.json`, ingest time, `mnv find` p50 and p95 over 100 queries, peak resident memory and store size at 1,000 and 10,000 generated meetings, with machine, versions and date. CI SHALL run the 1,000-meeting case with the `hash` embedder and fail beyond the floors set by design D3.

#### Scenario: CI floor
- **WHEN** the CI scale job runs at 1,000 meetings
- **THEN** it fails when ingest time exceeds 1.5 times, or memory or store size exceeds 1.2 times, the recorded values for the same runner; find times are divided by the time of a fixed reference work in the same job, and it fails when the median ratio exceeds 1.1 times or the p95 ratio 1.5 times the recorded ratio

#### Scenario: Incremental re-ingest
- **GIVEN** an ingested set of 1,000 meetings where 10 files changed
- **WHEN** ingest runs again
- **THEN** only the 10 changed meetings are re-processed, which the output counts show
