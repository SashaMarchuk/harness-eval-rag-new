## MODIFIED Requirements

### Requirement: SEM-003 Hybrid ranking
`mnv find "<query>"` SHALL, per store, take the top 50 items by BM25 and the top 50 by dot product with the query vector (SEM-001) and fuse them as `search.fusion` says: `convex` or `rrf`. The default SHALL be the ranking that the gate of RNK-002 recorded in `docs/audit/ranking.md`. Results of several stores SHALL be merged by fused score, ties by collection name, then id. Each hit SHALL keep its vector score and whether it had a keyword match.

#### Scenario: Convex arithmetic
- **GIVEN** `search.keyword_weight: 0.3`, the BM25 scores of the ranked lists of all searched stores min-max normalised together to [0, 1] and the vector scores likewise, using only scores present in each ranked list and assigning missing scores 0 after scaling
- **WHEN** an item has normalised keyword score 1.0 and vector score 0.5
- **THEN** its fused score is `0.3 * 1.0 + 0.7 * 0.5 = 0.65`

#### Scenario: Language guard
- **GIVEN** an English question and an item whose indexed text is Spanish, both languages known as design D3 states
- **WHEN** convex fusion scores the item, with or without a keyword match
- **THEN** its fused score is its normalised vector score

#### Scenario: Several stores
- **GIVEN** `search.fusion: convex` and two stores in the language of the question, where every item of the second has lower keyword and vector scores than the items of the first
- **WHEN** both are searched
- **THEN** no item of the second store is ranked above an item of the first

#### Scenario: Fusion arithmetic
- **GIVEN** `search.fusion: rrf`, an item ranked 1st by BM25 and 3rd by vector, and another ranked 2nd by both
- **WHEN** they are fused
- **THEN** the first scores `1/61 + 1/63`, the second `2/62`, and the first ranks higher

#### Scenario: Default weight
- **WHEN** the configuration has no `search.keyword_weight`
- **THEN** the weight equals `default_weight` in `docs/audit/fusion-tuning.json` (RNK-001)
