# answer Specification

## Purpose
Help readers answer questions from meetings they can read and trace each claim to its source.

## Requirements

### Requirement: ANS-001 Answer command and endpoint
`mnv ask "<question>" [--store DIR | --collection NAME ...] [--json]` and `POST /api/ask` (body `{"question", "collections"?}`, with an API key) SHALL retrieve the top `answer.retrieve_k` (20) hits with SEM-003 over the caller's readable collections, optionally rerank them (ANS-003), keep the best `answer.context_k` (8) within `answer.max_context_tokens` (6,000, counted as LAY-004), and call the `answer` role. The hits SHALL be sent inside a delimited block marked as data, not instructions.

#### Scenario: A cited answer
- **GIVEN** a store built from `data/` and a fake `answer` command that returns one claim citing a retrieved window
- **WHEN** the user runs `mnv ask "How long was the API down?" --store index`
- **THEN** the output shows the claim with the meeting title, speaker and time of the cited window

#### Scenario: Access applies
- **GIVEN** a user who cannot read `finance`
- **WHEN** the user calls `POST /api/ask` with `collections: ["finance"]`
- **THEN** no hit from `finance` reaches the `answer` role, and the answer abstains

### Requirement: ANS-002 Claims and citations
The `answer` role SHALL return `{"claims": [{"text", "citations": [hit id]}]}`. A claim with no citation, or citing an id that was not among the hits sent, SHALL be marked `uncited` without any model call. The system SHALL NOT change claim text. Each citation SHALL be shown as meeting title, date, speaker and time.

#### Scenario: An invented citation
- **GIVEN** a fake `answer` reply with one claim citing a hit that was sent and one citing an unknown id
- **WHEN** the answer is built
- **THEN** the second claim is `uncited` and no `classify` call is made for it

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

### Requirement: ANS-004 Support check
When `answer.support_check` (default off) is on and the `classify` role is on, each cited claim SHALL be scored with the question `Is this claim fully supported by the passage? Claim: <claim>` over the texts of its citations, and SHALL be marked `unsupported` when the score is below `answer.support_threshold` (0.5). The score SHALL be shown with the claim. The README SHALL state that the support model must cover the transcripts' languages.

#### Scenario: Two claims
- **GIVEN** a fake `classify` command that scores two cited claims 0.2 and 0.9
- **WHEN** the answer is built
- **THEN** the first claim is `unsupported` with score 0.20, the second carries 0.90

### Requirement: ANS-005 Abstention
The system SHALL abstain, answering that the available meetings do not contain the information and listing the closest hits, when no hit is readable; when no hit has a keyword match and the best vector score (SEM-003) is below `answer.min_similarity` (default off; tuned per embedder with EVAL-004); when reranking is on and the best probability is below `answer.min_relevance` (0.5); or when no claim is cited.

#### Scenario: Nothing relevant
- **GIVEN** `answer.min_similarity: 0.99` and the question `office wifi password`, none of whose tokens occur in `data/`
- **WHEN** `mnv ask` runs
- **THEN** no `answer` call is made, the reply says the meetings do not contain it, and the closest hits are listed

#### Scenario: Nothing cited
- **GIVEN** a fake `answer` reply whose only claim has no citation
- **WHEN** `mnv ask` runs
- **THEN** the reply abstains and shows the uncited claim marked `uncited`
