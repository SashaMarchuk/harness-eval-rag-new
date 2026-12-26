## ADDED Requirements

### Requirement: BEN-007 Questions in other languages
`tests/eval/bench/retrieval-gold-other-language.jsonl` SHALL hold at least 60 retrieval rows in the EVAL-003 format whose question is not in English, at least 15 in each of Spanish, French, German and Ukrainian, with the question's language in `language`, about English and non-English meetings. The set SHALL gain at least 3 synthetic Ukrainian meetings. BEN-001 counts, BEN-002 floors and RNK-001 tuning SHALL keep using `retrieval-gold.jsonl` only.

#### Scenario: Counts
- **WHEN** a test counts the rows by language
- **THEN** each of es, fr, de and uk has at least 15, at least 15 rows point at English meetings, and every relevant range exists
