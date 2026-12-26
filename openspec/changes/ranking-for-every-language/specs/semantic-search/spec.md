## MODIFIED Requirements

### Requirement: SEM-003 Hybrid ranking
`mnv find "<query>"` SHALL, per store, take the top 50 items by BM25 and the top 50 by dot product with the query vector (SEM-001) and fuse them as `search.fusion` says: `convex` (default) or `rrf`. Results of several stores SHALL be merged by fused score, ties by collection name, then id. Each hit SHALL keep its vector score and whether it had a keyword match.

#### Scenario: Convex arithmetic
- **GIVEN** `search.keyword_weight: 0.3`, and within one store the BM25 scores of the top list min-max normalised to [0, 1] and the vector scores likewise, with a missing score counting as 0
- **WHEN** an item has normalised keyword score 1.0 and vector score 0.5
- **THEN** its fused score is `0.3 * 1.0 + 0.7 * 0.5 = 0.65`

#### Scenario: Language guard
- **GIVEN** a multilingual-mode store, an English question with a confident language detection, and an item whose indexed text is Spanish with a keyword match
- **WHEN** convex fusion scores it
- **THEN** its keyword term is 0 and its fused score is `(1 - keyword_weight)` times its normalised vector score

#### Scenario: Fusion arithmetic
- **GIVEN** `search.fusion: rrf`, an item ranked 1st by BM25 and 3rd by vector, and another ranked 2nd by both
- **WHEN** they are fused
- **THEN** the first scores `1/61 + 1/63`, the second `2/62`, and the first ranks higher

#### Scenario: Default weight
- **WHEN** the configuration has no `search.keyword_weight`
- **THEN** the weight equals `default_weight` in `docs/audit/fusion-tuning.json` (RNK-001)
