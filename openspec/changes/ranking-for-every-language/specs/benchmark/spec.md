## ADDED Requirements

### Requirement: RNK-001 Fusion weight tuning
`uv run python bench/tune_fusion.py [--set DIR]` SHALL tune `search.keyword_weight` as design D2 states and write `docs/audit/fusion-tuning.json` with each fold's weight, each fold's held-out recall@5 and `default_weight`.

#### Scenario: Reproducible
- **WHEN** the tuning runs twice with the `hash` embedder
- **THEN** both JSON files are identical

### Requirement: RNK-002 Ranking quality gate
On the BEN-001 set with cached default weights, the held-out recall@5 of convex fusion with the language guard SHALL beat reciprocal rank fusion by the D4 quality rule, the `speaker` and `time` tags SHALL not lose (lower bound above -0.02), and the numbers SHALL be recorded in `docs/audit/ranking.md`; both language modes SHALL then be measured again and `docs/audit/language-modes.json` updated (TRN-006). CI SHALL keep BEN-002 floors for the `hash` embedder, re-measured in the same pull request.

#### Scenario: Gate
- **WHEN** `bench/compare.py` compares the reciprocal rank fusion run with the convex run on held-out questions
- **THEN** the recall@5 gain's 95% lower bound is above 0, and the per-tag lower bounds for `speaker` and `time` are above -0.02

### Requirement: RNK-003 Embedder decision under the new ranking
The milestone 10 embedding candidates SHALL be measured again with the new default ranking, overall and per tag, and the default embedder SHALL change only by the D4 rule. Without a change, the README SHALL document a `multilingual` embedder setting with its cross-language numbers and download size.

#### Scenario: Recorded decision
- **WHEN** `docs/audit/embeddings.md` is read
- **THEN** it holds the new-ranking table for every candidate, the cross-language rows, the D4 computation and the decision

#### Scenario: Old store after a change
- **GIVEN** the default embedder changed and a store built with the previous one
- **WHEN** `mnv find` runs on it
- **THEN** stderr is one line naming the embedder of the store, the configured one and the rebuild command, and the exit code is 1
