## MODIFIED Requirements

### Requirement: ANS-003 Optional reranking
When `answer.rerank` is `classify`, the retrieved hits SHALL be reordered by the `classify` role's probability for the question `Does this passage help answer: <question>?`, ties keeping the fused order. When it is `local`, they SHALL be reordered by the local cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` at a pinned revision, installed with the optional extra `rerank` and downloaded only on first use, ties keeping the fused order. When it is `off` (default), the fused order SHALL stay.

#### Scenario: Rerank by classify
- **GIVEN** three hits and a fake `classify` command that scores them 0.1, 0.9 and 0.5
- **WHEN** `mnv ask` runs with `answer.rerank: classify`
- **THEN** the hits reach the `answer` role in the order second, third, first

#### Scenario: Local reranking without the extra
- **GIVEN** `answer.rerank: local` and the `rerank` extra not installed
- **WHEN** `mnv ask` runs
- **THEN** stderr is one ONB-003 line naming the install command and the exit code is 1

#### Scenario: Local reranking order
- **GIVEN** `answer.rerank: local` and a fake cross-encoder that scores three hits 0.1, 0.9 and 0.5
- **WHEN** the hits are reranked
- **THEN** the order is the second, third, first; the README says the model is English-only
