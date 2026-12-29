# benchmark Specification

## Purpose
The benchmark gives maintainers a common set of synthetic meetings and questions for comparing search components. It records retrieval quality and resource costs to guide decisions about replacements.

## Requirements

### Requirement: BEN-001 Benchmark set
The repository SHALL hold a synthetic benchmark set under `tests/eval/bench/`: a `meetings/` folder of transcripts and a gold file `retrieval-gold.jsonl` in the EVAL-003 format, plus `answer-gold.jsonl` in the EVAL-004 format. A `README.md` there SHALL state that every meeting is synthetic and written for this project, and SHALL list the counts below. A test SHALL check every count.

#### Scenario: Size and spread
- **WHEN** the set is counted
- **THEN** it holds at least 40 meetings and at least 240 retrieval rows; the meetings use at least 5 of the supported readers (WebVTT, SRT, Whisper JSON, DOCX, speaker lines, paragraphs); at least 8 meetings are in languages other than English, covering at least 3 such languages; at least 6 meetings are distractors that share a topic with another meeting but not its answers

#### Scenario: Hard questions
- **WHEN** the retrieval rows are classified by the tags in their `tags` field
- **THEN** at least 40% are tagged `paraphrase` and share no content word (after lower-casing and removing stop words of the row's language) with the text of their relevant utterances, which the test checks; at least 15% are tagged `speaker` or `time`; at least 10% are tagged `cross-language` (query language differs from the meeting language); at least 10% need two relevant ranges (`multi`)

#### Scenario: Answer rows
- **WHEN** `answer-gold.jsonl` is read
- **THEN** it holds at least 60 rows and at least 15 of them have `relevant: []` (unanswerable)

#### Scenario: Valid gold
- **WHEN** each gold row is checked against the parsed meetings
- **THEN** every relevant range names an existing meeting and utterance positions inside it, and every `qid` is unique

### Requirement: BEN-002 Recorded baseline with headroom
The repository SHALL record the baseline of the current default configuration on the BEN-001 set in `docs/audit/baseline.json` and SHALL add CI floors for the hash embedder on that set.

#### Scenario: Headroom
- **WHEN** retrieval is evaluated on the BEN-001 set with the default configuration and cached model2vec weights
- **THEN** `recall@5` is at most 0.85, and the measured `recall@5`, `mrr@10` and `ndcg@10` with tool versions, date and machine are in `docs/audit/baseline.json`

#### Scenario: CI floors
- **WHEN** CI evaluates the BEN-001 set with the `hash` embedder
- **THEN** it fails if `recall@5` or `mrr@10` drops more than 0.02 below the value measured in the same pull request that adds the floors

### Requirement: BEN-003 Benchmark runner
`uv run python bench/run.py --area AREA --candidate NAME [--set DIR] [--json]` SHALL index the set with one candidate, an adapter in `bench/candidates/<area>/`, and report its quality and cost as the scenarios state. Extra packages SHALL come only through `uv run --with`; `pyproject.toml` and `uv.lock` SHALL NOT change.

#### Scenario: Reported numbers
- **WHEN** a run ends
- **THEN** it reports `recall@5`, `recall@10`, `mrr@10` and `ndcg@10`, overall and per tag, index build time, query p50 and p95 over all rows, peak resident memory, index size on disk and the installed size of extra packages

#### Scenario: Current pipeline as a candidate
- **WHEN** `bench/run.py --area embeddings --candidate current --json` runs with the `hash` embedder
- **THEN** its quality numbers equal those of `mnv eval retrieval` on the same set and configuration

#### Scenario: Paired comparison
- **WHEN** `bench/compare.py A.json B.json` runs on two result files
- **THEN** it prints the gain of B over A for each quality metric with a paired bootstrap 95% interval (10,000 resamples, seed 0) and the relative change of each cost metric, and the output of two runs is identical

#### Scenario: Missing package
- **WHEN** a candidate's package is not supplied
- **THEN** the runner exits with code 2 and one line naming the package and the `uv run --with` command

### Requirement: BEN-004 Area audits
For each area SHALL exist `docs/audit/<area>.md` with a table of the current component and at least three open alternatives that run locally on CPU, each with its license, version, the BEN-003 numbers on the BEN-001 set and the source of the candidate. Areas: `chunking`, `embeddings`, `store`, `lexical-fusion`, `reranking`, `metrics`, `readers`, `packaging`. A result that could not be measured SHALL say why. Result files SHALL be committed under `bench/results/<area>/`.

#### Scenario: Metrics cross-check
- **WHEN** the `metrics` audit runs
- **THEN** `recall@k`, `mrr@10` and `ndcg@k` of `mnv eval retrieval` agree with at least one established library (for example `ranx` or `pytrec_eval`) to 4 decimals on the BEN-001 rows, or each difference is explained by a documented definition

#### Scenario: Readers
- **WHEN** the `readers` audit runs
- **THEN** it reports the share of files parsed with correct speakers, times and text on a fixture set of synthetic exports in the formats of at least 5 common meeting tools, for the current readers and at least one alternative parser per format

#### Scenario: Packaging
- **WHEN** the `packaging` audit runs
- **THEN** it reports, for each install method measured (at least `uv tool install`, `pipx` and one single-file or container method), the commands, download size and time from a clean environment to the first search result on macOS and Linux, and whether Windows was measured

### Requirement: BEN-005 Decision report
`docs/audit/REPORT.md` SHALL list each area's decision: keep, or replace with a named candidate, decided only by the D4 rule of the design with the numbers that decide it. Each replacement SHALL carry the follow-up work it needs (dependency, migration of existing stores, documentation).

#### Scenario: Rule applied
- **WHEN** a reviewer recomputes a decision from the committed result files with `bench/compare.py`
- **THEN** the decision follows from the printed intervals and cost changes as the D4 rule states

### Requirement: BEN-006 CI time
CI SHALL run the full offline suite and the BEN-002 floors so that every job ends within its timeout with at least 3 minutes to spare on the GitHub-hosted runner.

#### Scenario: Job time
- **WHEN** the CI workflow runs on a pull request
- **THEN** each job's run time on the last three runs of the pull request is at least 3 minutes below its `timeout-minutes`

### Requirement: BEN-007 Questions in other languages
`tests/eval/bench/retrieval-gold-other-language.jsonl` SHALL hold at least 60 retrieval rows in the EVAL-003 format whose question is not in English, at least 15 in each of Spanish, French, German and Ukrainian, with the question's language in `language`, about English and non-English meetings. The set SHALL gain at least 3 synthetic Ukrainian meetings. BEN-001 counts, BEN-002 floors and RNK-001 tuning SHALL keep using `retrieval-gold.jsonl` only.

#### Scenario: Counts
- **WHEN** a test counts the rows by language
- **THEN** each of es, fr, de and uk has at least 15, at least 15 rows point at English meetings, and every relevant range exists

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
