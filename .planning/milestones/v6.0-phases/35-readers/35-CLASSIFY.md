# Phase 35 (Readers, ticket #76): classification

Path: full. Phase: 35 (already in `.planning/ROADMAP.md`; no new phase added).

Requirement text lives in `openspec/changes/add-providers-and-readers/specs/sources/spec.md`
(SRC-005 to SRC-009) and `.../specs/ingest/spec.md` (ING-001, ING-002). This file only records
where each point the ticket left open is answered.

| Point | Answer source |
|---|---|
| Formats and reader order; explicit choice wins | SRC-005; ticket comment 4 |
| Parse report fields; zero utterances is an error | SRC-009; ticket comment 4 |
| Lost-text checks per fixture (reader, count, first speaker, first start, words in order) | SRC-005, SRC-007 scenarios; ticket comment 4 |
| Header, title and date order | SRC-008; ticket comment 4 |
| Which header lines are a date or duration (never the title) | ticket comment 78 (closed set, English only) |
| WebVTT cue ids `Date: cue-one` / `#cue-one` before a timing line | ticket comment 11 |
| Source-configured format, `mnv add --format`, one-line sync/add summary | out of scope here: ticket #77 (phase 36, SRC-001 to SRC-004); ticket comment 11. #76 checks selection and report formatting through the reader interface |
| Meeting id used as the fallback title | SRC-004 id rule on the file name; the caller may pass an id (the manifest from #77) |
| Drive created time for the date fallback | optional reader input; supplied by #77 |
| 300-word unpunctuated sample language | SRC-007 scenario (Ukrainian); comment 78's "English only" covers the title rule only |
| `Unknown` / `--:--:--` display in index, search, semantic, API and web page | ING-002; the web page change needs a screenshot in the PR (PRC-001) |
| DOCX dependency | `python-docx` (tasks.md group 4) |
| Later verify regressions (URL query text, inline clock not a speaker, TXT continuation count) | orchestrator assumptions in ticket comments 71, 81, 92; not contested by a person |
| Existing code to extend | `src/mnv/ingest.py` (`parse_txt` currently drops stray lines; `Utterance` has no end time and a non-null speaker/start) |

Open points: none.
