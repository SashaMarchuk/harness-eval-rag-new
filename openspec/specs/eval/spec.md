# eval Specification

## Purpose
Measure retrieval, answers, summaries and extraction on a team's own examples. Compare configurations and repeat evaluations with recorded replies.

## Requirements

### Requirement: EVAL-002 Per-stage eval command
`mnv eval <stage> --gold FILE [options]` SHALL evaluate one stage (`retrieval`, `answer`, `summary`, `extraction`) on a gold file of UTF-8 JSON lines, without any evaluation library. An invalid line SHALL fail the run with its line number. Metrics SHALL be means over rows; rows where a metric is undefined SHALL be excluded and counted. Without a stage, `mnv eval` SHALL keep the EVAL-001 behaviour.

#### Scenario: Options
- **WHEN** `mnv eval --help` runs
- **THEN** it lists `--config FILE`, `--compare A.yaml B.yaml`, `--collection NAME`, `--type T`, `--k K ...`, `--limit N`, `--replay DIR`, `--record`, `--json` and `--dry-run`

#### Scenario: A bad gold line
- **GIVEN** a gold file whose third line is not JSON
- **WHEN** `mnv eval retrieval --gold` runs on it
- **THEN** one error names line 3 and the exit code is 1

#### Scenario: Output formats
- **WHEN** a stage runs with `--json`
- **THEN** it prints one object `{stage, config_hash, n, excluded, metrics, rows}`, where `config_hash` is the SHA-256 of the canonical JSON of the effective configuration without secrets; with `--dry-run` it prints the number of rows and, per role, the calls it can count without calling (for the answer stage, judge calls as `one per claim`), and calls nothing

### Requirement: EVAL-003 Retrieval metrics
A retrieval row SHALL be `{"qid", "query", "relevant": [{"meeting_id", "first", "last", "grade"?}]}`, utterance positions inclusive, grade default 1. A hit SHALL be relevant when its utterance range overlaps a relevant range of the same meeting. Retrieval SHALL rank windows unless `--type` says otherwise, and report `recall@k`, `mrr@10` and `ndcg@k` for k in `--k` (default 5 and 10), as the scenarios define.

#### Scenario: Metric definitions
- **WHEN** one row is scored
- **THEN** each relevant range gives its gain once, at the first hit that overlaps it (a hit overlapping several uncredited ranges takes the highest grade); `recall@k` is the share of relevant ranges credited in the top k; `ndcg@k` uses discount `log2(rank + 1)` and an ideal ranking of all relevant grades sorted descending; `mrr@10` uses the first hit that overlaps any relevant range

#### Scenario: Metric arithmetic
- **GIVEN** one row whose single relevant range is hit only at rank 2
- **WHEN** retrieval is scored
- **THEN** `mrr@10` is 0.50, `recall@1` is 0.00 and `ndcg@5` is `1 / log2(3)`, printed as 0.63

#### Scenario: Gold survives re-chunking
- **GIVEN** a gold file and a store rebuilt with `layers.window_max_tokens: 100`
- **WHEN** retrieval is scored
- **THEN** the run succeeds without editing the gold file

### Requirement: EVAL-004 Answer metrics
An answer row SHALL be `{"qid", "query", "relevant", "reference_answer"?}`. The system SHALL run ANS-001 per row and report `context_precision` (relevant hits sent / hits sent), `faithfulness` (claims the `judge` finds supported by their cited text / claims), `correctness` for rows with a reference, `abstention_accuracy` and `false_abstention`, as the scenarios define.

#### Scenario: Abstention
- **GIVEN** gold rows with `relevant: []` (unanswerable) and rows with ranges (answerable)
- **WHEN** the answer stage is scored
- **THEN** `abstention_accuracy` is the share of unanswerable rows where the system abstained, `false_abstention` the share of answerable rows where it did, and abstained rows are excluded from `faithfulness` and counted

#### Scenario: Correctness
- **GIVEN** a row with `reference_answer`
- **WHEN** it is scored
- **THEN** `correctness` is the `judge` verdict (1, 0.5 or 0) with the rubric `correct`

#### Scenario: Faithfulness arithmetic
- **GIVEN** a scripted judge that supports 2 of 3 claims of one answer
- **WHEN** the answer stage is scored
- **THEN** `faithfulness` is 0.67

### Requirement: EVAL-005 Summary metrics
A summary row SHALL be `{"meeting_id", "key_points": [text]}`. The system SHALL report `coverage` (key points the `judge` finds expressed in the enriched meeting summary of ENR-002 / key points) and `faithfulness` (summary sentences the judge finds supported by the 3 segments most similar to the sentence / sentences). Sentences end at `.`, `!` or `?` followed by whitespace, or at a line break.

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
`--compare A.yaml B.yaml` SHALL run one stage under two configurations on the same gold and print each metric for both and the difference. Each compared configuration SHALL name its own built `index_dir`. With `--replay DIR`, replies of every chat role SHALL be read from JSON lines keyed by the SHA-256 of role, model and prompt; a miss SHALL fail unless `--record` is given. CI SHALL gate retrieval live and replay the other stages, as the scenarios state.

#### Scenario: Compare two embedders
- **GIVEN** two configs that differ only in the embedder and `index_dir`
- **WHEN** `mnv eval retrieval --compare a.yaml b.yaml` runs
- **THEN** it prints each metric for `a`, `b` and the difference

#### Scenario: A replay miss
- **GIVEN** a replay folder without a reply a run needs
- **WHEN** `mnv eval answer --replay replay/` runs without `--record`
- **THEN** it fails naming the role and the missing key, and makes no provider call

#### Scenario: Missing stores
- **GIVEN** a compared configuration whose `index_dir` holds no store
- **WHEN** `--compare` runs
- **THEN** one error line names that configuration, nothing is built, and the exit code is 1

#### Scenario: CI gates
- **GIVEN** `tests/eval/retrieval-gold.jsonl` (the 20 EVAL-001 questions as EVAL-003 rows, each with its expected utterance as the relevant range) and a store built from `data/` with the `hash` embedder
- **WHEN** CI runs
- **THEN** it fails when `recall@5` is below 0.90 or `mrr@10` is below 0.85. These thresholds are 0.10 below the measured values of 1.00 and 0.95 respectively. The answer, summary and extraction stages run from committed replay files.
