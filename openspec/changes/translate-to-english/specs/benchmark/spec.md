## ADDED Requirements

### Requirement: BEN-007 Questions in other languages
The BEN-001 set SHALL gain at least 60 retrieval rows whose question is not in English, tagged `query-language`, at least 15 in each of Spanish, French, German and Ukrainian, about meetings in English and in other languages, with the question's language in the row's `language` field. A test SHALL check the counts and that every relevant range exists.

#### Scenario: Counts
- **WHEN** the rows tagged `query-language` are counted by language
- **THEN** each of es, fr, de and uk has at least 15, and at least a third of all such rows point at English meetings
