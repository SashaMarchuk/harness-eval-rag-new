## ADDED Requirements

### Requirement: RNK-001 Fusion weight tuning
`uv run python bench/tune_fusion.py --qmsum DIR` SHALL tune `search.keyword_weight` on BEN-001 and QMSum as design D2 states and write `docs/audit/fusion-tuning.json` with each fold's weight, the held-out recall@5 of each fold and set, the mean recall@5 of every weight on each set, and `default_weight`.

Tuning and the RNK-002 gate SHALL search all QMSum validation and test meetings in one store for every question, with folds splitting only the questions by meeting.

#### Scenario: Reproducible
- **WHEN** the tuning runs twice with the `hash` embedder
- **THEN** both JSON files are identical

#### Scenario: Both sets count
- **GIVEN** a small fake set on which weight 0 is best and another on which weight 1 is best
- **WHEN** the tuning runs on both
- **THEN** each weight's value is the average of its two means, and not the mean over all questions

### Requirement: RNK-002 Ranking quality gate
Held-out convex fusion with the language guard SHALL be compared with reciprocal rank fusion with cached default weights and recorded in `docs/audit/ranking.md`. It SHALL become the default only when the 95% lower bound of the recall@5 gain is above 0 on QMSum and above -0.02 on BEN-001 and on its `speaker` and `time` tags; otherwise `rrf` SHALL stay the default and the record SHALL say so. CI SHALL keep the BEN-002 floors for the `hash` embedder, re-measured in the same pull request.

#### Scenario: Gate
- **WHEN** `bench/compare.py` compares the two rankings on held-out questions of each set
- **THEN** it reports the gain and its 95% interval for each set and tag, and whether the gate passes

#### Scenario: Modes measured again
- **WHEN** the default ranking changes
- **THEN** both language modes are measured again and `docs/audit/language-modes.json` is updated (TRN-006)

### Requirement: RNK-003 Embedder decision under the new ranking
The milestone 10 embedding candidates SHALL be measured again with the new default ranking in both language modes, on BEN-001 with its tags, BEN-007 and QMSum. The default embedder of each mode SHALL change only by the D4 rule of `audit-open-alternatives`. When `models.embed` is not set, a command on an existing store SHALL use the embedder the store records.

#### Scenario: Recorded decision
- **WHEN** `docs/audit/embeddings.md` is read
- **THEN** it holds one table per mode for every candidate with the cross-language rows, download size and query time, the D4 computation and both decisions

#### Scenario: Old store, embedder not set
- **GIVEN** a store built with the previous default and no `models.embed` in the configuration
- **WHEN** `mnv find` runs on it
- **THEN** it searches with the embedder of the store and the exit code is 0

#### Scenario: Old store, another embedder set
- **GIVEN** a store built with one embedder and `models.embed` set to another
- **WHEN** `mnv ingest` or `mnv build` runs on it
- **THEN** stderr is one line naming both embedders and the rebuild command, the store is unchanged and the exit code is 1 (STO-002); `mnv find` searches with the embedder of the store
