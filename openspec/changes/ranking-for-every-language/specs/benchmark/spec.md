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
The milestone 10 candidates SHALL be measured in both modes on BEN-001 by tag, BEN-007 and QMSum with the new ranking. Selection SHALL use D4 paired 95% recall@5 gains over potion-base-8M and design D5. Timings SHALL repeat in alternating order. Existing stores SHALL retain their recorded embedder when models.embed is unset.

#### Scenario: Multilingual decision
- **WHEN** candidates are compared on the 114 pooled questions and all 481 QMSum questions in one store of 70 meetings
- **THEN** Multilingual mode SHALL select the largest pooled gain among candidates with lower bounds above zero on the combined BEN-001 cross-language and BEN-007 questions and above -0.03 on QMSum. The audit and README SHALL quantify the accepted same-language loss.

#### Scenario: English decision
- **WHEN** candidates are compared in english mode
- **THEN** English mode SHALL require a lower bound above zero on either BEN-001 with recorded translations or QMSum and above -0.02 on the other. If no candidate passes, the mode SHALL keep `potion-base-8M`.

#### Scenario: New defaults
- **WHEN** a default changes
- **THEN** Changed defaults SHALL apply only to new stores. Before a new multilingual store downloads the larger default, stderr SHALL show one line naming the model and its 512 MB size. `mnv doctor` SHALL report the mode's model and cache status.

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
