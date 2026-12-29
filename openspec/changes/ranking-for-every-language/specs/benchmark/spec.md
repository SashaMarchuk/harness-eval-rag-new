## ADDED Requirements

### Requirement: RNK-001 Fusion weight tuning
The tuning command `uv run python bench/tune_fusion.py --qmsum DIR` SHALL use the cached default embedder and D2 to choose `search.keyword_weight`. It SHALL write `docs/audit/fusion-tuning.json` with weights and held-out recall@5 per fold and set, mean recall@5 per weight and set, and `default_weight`.

Tuning and the gate SHALL search all QMSum validation and test meetings in one store. Folds split only questions by meeting.

#### Scenario: Reproducible
- **WHEN** the tuning runs twice with the `hash` embedder and temporary output paths
- **THEN** both JSON files are identical

#### Scenario: Smaller gain wins
- **GIVEN** one weight gains strongly on one set and loses on the other, and another gains on both
- **WHEN** tuning maximises the smaller recall@5 gain over rrf, breaking ties by larger mean gain then larger weight
- **THEN** the weight gaining on both wins

### Requirement: RNK-002 Ranking quality gate
The gate SHALL compare guarded convex fusion with rrf on held-out questions using cached default weights. It SHALL record the decision in `docs/audit/ranking.md`. Convex SHALL become the default only if the 95% lower bound of recall@5 gain exceeds 0 on QMSum and −0.02 on BEN-001 overall and its speaker and time tags. Otherwise rrf SHALL remain the default. CI SHALL keep the BEN-002 hash floors remeasured in the same pull request.

#### Scenario: Independent training check
- **WHEN** tuning has selected the weight
- **THEN** the gate tests it once on the unused QMSum training split in one store
- **AND** the lower bound must exceed 0 for convex to become the default

#### Scenario: Gate
- **WHEN** `bench/compare.py` compares the two rankings on held-out questions of each set
- **THEN** it reports the gain and its 95% interval for each set and tag, and whether the gate passes

#### Scenario: Modes measured again
- **WHEN** the default ranking changes
- **THEN** both language modes are measured again and `docs/audit/language-modes.json` is updated (TRN-006)

### Requirement: RNK-003 Embedder decision under the new ranking
The milestone 10 embedding candidates SHALL be measured again with the default ranking in both language modes, on BEN-001 with its tags, BEN-007 and QMSum, with all QMSum meetings in one store. The default embedder of each mode SHALL change only by the rule of design D5. When no embedder is configured (no `models` section, `--embedder` or `MNV_EMBEDDER`), every command on an existing store SHALL use the embedder the store records.

#### Scenario: Larger download
- **WHEN** a default model of more than 100 MB is downloaded
- **THEN** before the download, one line on standard error SHALL name the model and its size

#### Scenario: Multilingual mode
- **WHEN** the candidates are compared in multilingual mode
- **THEN** a candidate qualifies when the lower bound of its recall@5 gain is above 0 on the cross-language questions of BEN-001 and the questions of BEN-007 together, and above -0.03 on QMSum; the largest gain wins, and the audit and the README name its loss on questions in the language of the meeting

#### Scenario: English mode
- **WHEN** the candidates are compared in english mode with recorded translations
- **THEN** a candidate replaces potion-base-8M only when the lower bound of its recall@5 gain is above 0 on one of BEN-001 and QMSum and above -0.02 on the other, and when a candidate has a larger download than potion-base-8M, its lower bound is also above 0 on the QMSum training split in one store

#### Scenario: Two stores with different embedders
- **GIVEN** two stores built with different embedders and no embedder is configured (no `models` section, `--embedder` or `MNV_EMBEDDER`)
- **WHEN** one search reads both
- **THEN** each store is searched with its own embedder and the exit code is 0

#### Scenario: Recorded decision
- **WHEN** `docs/audit/embeddings.md` is read
- **THEN** it holds one table per mode for every candidate with the cross-language rows, download size and query time, the D4 computation and both decisions

#### Scenario: Old store, embedder not set
- **GIVEN** a store built with the previous default and no embedder is configured (no `models` section, `--embedder` or `MNV_EMBEDDER`)
- **WHEN** `mnv find` runs on it
- **THEN** it searches with the embedder of the store and the exit code is 0

#### Scenario: Old store, another embedder set
- **GIVEN** a store built with one embedder and `models.embed` set to another
- **WHEN** `mnv ingest` or `mnv build` runs on it
- **THEN** stderr is one line naming both embedders and the rebuild command, the store is unchanged and the exit code is 1 (STO-002); `mnv find` searches with the embedder of the store
