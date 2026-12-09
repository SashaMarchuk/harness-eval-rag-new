## ADDED Requirements

### Requirement: EVAL-002 Per-stage eval command
`mnv eval <stage> --gold FILE [--config FILE] [--collection NAME] [--limit N] [--json] [--dry-run]` SHALL evaluate one stage (`retrieval`, `answer`, `summary`, `extraction`) on a gold file of UTF-8 JSON lines, without any evaluation library. An invalid line SHALL fail the run with its line number. Metrics SHALL be means over rows; rows where a metric is undefined SHALL be excluded and counted. Without a stage, `mnv eval` SHALL keep the EVAL-001 behaviour.

#### Scenario: A bad gold line
- **GIVEN** a gold file whose third line is not JSON
- **WHEN** `mnv eval retrieval --gold` runs on it
- **THEN** one error names line 3 and the exit code is 1

#### Scenario: Output formats
- **WHEN** a stage runs with `--json`
- **THEN** it prints one object `{stage, config_hash, n, excluded, metrics, rows}`; with `--dry-run` it prints the number of judge calls it would make and calls nothing

### Requirement: EVAL-003 Retrieval metrics
A retrieval row SHALL be `{"qid", "query", "relevant": [{"meeting_id", "first", "last", "grade"?}]}`, utterance positions inclusive, grade default 1. A hit SHALL be relevant when its utterance range overlaps a relevant range of the same meeting. The system SHALL report `recall@k` (relevant ranges covered in the top k / relevant ranges), `mrr@10` and `ndcg@k` (gain = grade, discount `log2(rank + 1)`), for k in `--k` (default 5 and 10).

#### Scenario: Metric arithmetic
- **GIVEN** one row whose single relevant range is hit only at rank 2
- **WHEN** retrieval is scored
- **THEN** `mrr@10` is 0.50, `recall@1` is 0.00 and `ndcg@5` is `1 / log2(3)`, printed as 0.63

#### Scenario: Gold survives re-chunking
- **GIVEN** a gold file and a store rebuilt with `layers.window_max_tokens: 200`
- **WHEN** retrieval is scored
- **THEN** the run succeeds without editing the gold file

### Requirement: EVAL-004 Answer metrics
An answer row SHALL be `{"qid", "query", "relevant", "reference_answer"?}`. The system SHALL run ANS-001 per row and report `context_precision@k` (relevant hits among the k sent to the `answer` role / k), `faithfulness` (claims the `judge` role finds fully supported by their cited text / claims; an answer with no claims scores 0) and, for rows with a reference, `correctness` (judge verdict 1, 0.5 or 0 against the reference).

#### Scenario: Faithfulness arithmetic
- **GIVEN** a scripted judge that supports 2 of 3 claims of one answer
- **WHEN** the answer stage is scored
- **THEN** `faithfulness` is 0.67

### Requirement: EVAL-005 Summary metrics
A summary row SHALL be `{"meeting_id", "key_points": [text]}`. The system SHALL report `coverage` (key points the `judge` role finds expressed in the meeting summary / key points) and `faithfulness` (summary sentences the judge finds supported by the 3 segments most similar to the sentence / sentences).

#### Scenario: Coverage arithmetic
- **GIVEN** a scripted judge that finds 3 of 4 key points
- **WHEN** the summary stage is scored
- **THEN** `coverage` is 0.75

### Requirement: EVAL-006 Extraction metrics
An extraction row SHALL be `{"meeting_id", "items": [{"type", "first", "last"}]}`. A predicted item SHALL match a gold item of the same type when the Jaccard overlap of their utterance ranges is at least 0.5, one to one, highest overlap first. The system SHALL report precision, recall and F1 per type and micro-averaged, each 0 when its denominator is 0.

#### Scenario: Overlap too small
- **GIVEN** a gold commitment over utterances 3 to 6 and a predicted commitment over 5 to 8
- **WHEN** extraction is scored
- **THEN** the overlap is 2/6, the items do not match, and precision and recall for `commitment` are 0

### Requirement: EVAL-007 Comparison, judge cache and CI
`--compare A.yaml B.yaml` SHALL run one stage under two configurations on the same gold and print each metric for both and the difference. With `--judge-cache DIR`, judge replies SHALL be read from JSON lines keyed by the SHA-256 of role, model and prompt; a miss SHALL fail unless `--record` is given. CI SHALL run retrieval live with the `hash` embedder against thresholds, and the judged stages only from committed recorded replies.

#### Scenario: Compare two embedders
- **GIVEN** two configs that differ only in the embedder
- **WHEN** `mnv eval retrieval --compare a.yaml b.yaml` runs
- **THEN** it prints each metric for `a`, `b` and the difference

#### Scenario: A cache miss
- **GIVEN** a judge cache without the reply a run needs
- **WHEN** `mnv eval answer --judge-cache cache/` runs without `--record`
- **THEN** it fails naming the missing key, and makes no provider call
