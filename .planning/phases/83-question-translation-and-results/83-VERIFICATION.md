---
phase: 83-question-translation-and-results
verified: 2026-12-28T18:23:11Z
status: human_needed
score: 8/8 must-haves verified
covered_files: [".planning/phases/83-question-translation-and-results/83-01-PLAN.md",".planning/phases/83-question-translation-and-results/83-01-SUMMARY.md",".planning/phases/83-question-translation-and-results/83-02-PLAN.md",".planning/phases/83-question-translation-and-results/83-02-SUMMARY.md",".planning/phases/83-question-translation-and-results/83-03-PLAN.md",".planning/phases/83-question-translation-and-results/83-03-SUMMARY.md",".planning/phases/83-question-translation-and-results/83-04-PLAN.md",".planning/phases/83-question-translation-and-results/83-04-SUMMARY.md","README.md","docs/question-search.png","openspec/changes/translate-to-english/design.md","src/mnv/answer.py","src/mnv/api.py","src/mnv/cli.py","src/mnv/enrich.py","src/mnv/enrich_items.py","src/mnv/enrich_store.py","src/mnv/evidence.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/mcp_fetch.py","src/mnv/mcp_search.py","src/mnv/read_budget.py","src/mnv/role_contracts.py","src/mnv/semantic.py","src/mnv/translation.py","src/mnv/web.py","tests/test_bilingual_quotes.py","tests/test_bilingual_results.py","tests/test_config_docs.py","tests/test_http_audit.py","tests/test_http_limits.py","tests/test_question_answer.py","tests/test_question_mcp.py","tests/test_question_translation.py","tests/test_question_web.py"]
covered_digest: "v4:sha256:38f2e5f3582a9f94c7861758f797685757635e695775b6cf8a923c045bfad5cc"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: Inspect the visual layout of the search page.
    expected: Check spacing and line wrapping at narrow widths.
    why_human: The HTTP tests check HTML content and destinations. They do not measure visual layout.
---

# Phase 83 verification

Initial verification of the question translation and results phase at `b8d22ff`. The roadmap lists two IDs and no separate success criteria. All four plans map to those IDs in the milestone requirements. The source is [the translation specification](../../../openspec/changes/translate-to-english/specs/translation/spec.md). The [design](../../../openspec/changes/translate-to-english/design.md) and ticket comments 13 and 15 guided the checks.

## Observable results

| Plan task | Reference | Verdict | Evidence |
|---|---|---|---|
| 83-01-01 | TRN-004 | Verified | `test_ukrainian_find_json` captured the same recorded English input at keyword tokenization and embedding. The JSON carried both questions, uk and translated, including for zero hits. Plain output showed both forms. A failed translation fed the original to both paths. |
| 83-01-01 | TRN-008 | Verified | The same test found Ada at second 1. `test_evidence` checked the three fields on individual utterances and combined source ranges. `test_find_output` checked both CLI formats. |
| 83-02-01 | TRN-004 | Verified | `test_semantic` captured the English vector input and both questions. The empty reply case used the original and printed the failure status. |
| 83-02-02 | TRN-008 | Verified | `test_mcp_hit` returned “The meeting will be on Monday morning”, “La reunión será el lunes por la mañana” and es in concise and detailed search. Get returned the source, parent and neighbours. `test_alternate_serializers` checked the alternate path. |
| 83-03-01 | TRN-004 | Verified | `test_cli_answer` and `test_http_answer` recorded Ukrainian input to the translator, English input to retrieval and uk in the answer prompt. Both returned “У понеділок”. `test_answer_fallback` exercised failure and unavailability in both paths. |
| 83-03-02 | TRN-008 | Verified | The answer tests matched Ada, 00:00:04, es and both texts. Plain output put the original first. The abstention case checked closest hits. `test_bilingual_quotes` retained both valid quotes, rejected five invalid items and rechecked the source after an edit. |
| 83-04-01 | TRN-004 | Verified | `test_web_question` captured inputs for the page and API search with recorded, failed and unavailable translations. It checked both forms, status, escaping and source links. `test_empty_results_keep_question` checked metadata with no hits. |
| 83-04-02 | TRN-008 | Verified | The page and API returned the Spanish source, English text, es, speaker and time. `test_show` compared exact lines, including two spaces before English and no repeated English-only text. The README tests checked the configuration table and short-question limit. |

## Offline measurements

The focused command below passed 67 tests in 6.28 seconds. The detector ran locally with hash embeddings, recorded replies and fakes. No live provider was used.

```sh
HF_HUB_OFFLINE=1 uv run --offline pytest -q -s tests/test_question_translation.py tests/test_bilingual_results.py tests/test_question_mcp.py tests/test_question_answer.py tests/test_bilingual_quotes.py tests/test_question_web.py tests/test_config_docs.py
```

`test_offline_accuracy` checked fixture sizes and counted calls to the fake translator. The two runs produced these results.

| Store | Wrong choices in retrieval-gold-other-language.jsonl | English calls in retrieval-gold.jsonl |
|---|---:|---:|
| English only | 0/60 | 0/240 |
| English plus the question language, with uk added for the English set | 0/60 | 0/240 |

The same test recorded zero calls for “Atlas budget”, “pricing decision” and “who owns billing” in the English store. `test_threshold` covered 0.4 and 0.399 on a single character. `test_collection_shares` checked two separate 10% shares, a lower share and an empty collection. `test_mixed_store_inputs` observed English and original inputs for the respective stores. `test_excluded_store_does_not_influence_language` checked the search scope. `test_failure` covered missing, empty, whitespace, oversized and exceptional replies. `test_unsupported_and_unavailable` simulated a missing runtime. `test_configured_provider` recorded the explicitly selected provider through a fake.

The README table lists local for the translator. The question section records the one- or two-word caveat. Its confidence wording still describes the earlier rule. The updated D4 question paragraph and the executable threshold agree. The ingest paragraphs were unchanged.

## Named checks

Each command used `HF_HUB_OFFLINE=1 uv run --offline pytest -q` followed by the indicated node.

| Node | Result | Observation |
|---|---|---|
| tests/test_question_translation.py::test_ukrainian_find_json | 1 passed | Ukrainian scenario |
| tests/test_question_mcp.py::test_mcp_hit | 2 passed | Spanish scenario |
| tests/test_question_web.py::test_duplicate_meeting_links | 1 passed | The alpha and beta links had separate collection parameters and the same t-1 anchor. Both destination pages and API rows matched their own speaker and text. The single-store path also passed in test_web_question. |
| tests/test_bilingual_results.py::test_long_original_output | 1 passed | Both plain commands printed one line with two 200-character previews. Find JSON retained both 204-character strings. |
| tests/test_question_translation.py::test_unsupported_japanese | 1 passed | The detector ranked ja at 0.9837 for “週末の予定は？”. The original query and ja appeared with “not translated” and the translator spy received no call. |

## Source and wiring

The GSD artifact checks passed for all seven test files. The automated link checker missed the Python module imports. Direct inspection and the runtime checks verified all four paths.

| Plan | Source trace |
|---|---|
| 83-01 | `find.py:30,474` imports and calls `prepare_question` after preflight. `translation.py:137` selects the fallback only below 0.4. The store query counts utterances per language. The local support check returns the fallback before translation. |
| 83-02 | `mcp_search.py:19,205,229` imports search as search_stores and passes hits to _result. `mcp_fetch.py:83,255` reads evidence for stored rows. `semantic.py:219` uses the prepared vector input. `cli.py:886` formats both previews. |
| 83-03 | `cli.py:931` calls answer_result directly. `http_server.py:85` calls build_answer, which delegates to the same function. `answer.py:73,98` attaches evidence and passes the language. `enrich_items.py:123-129` checks separate cited streams. |
| 83-04 | `cli.py:1078` calls create_app. `api.py:175,224,328` connects search and meeting rows to the page. `web.py:72,85,153` builds the links and escapes stored text. |

`evidence.py:25-46` aggregates the stored utterance text in position order and derives the language from those rows. The CLI, answer, MCP and web paths receive actual store data. The test files use literal expected strings and independent gold labels. No disabled checks, circular expectations or unresolved debt markers surfaced in the changed code. No phase probes or deferred decision blocks were declared.

## Repository checks

The final run on the corrected code used `HF_HUB_OFFLINE=1 uv run --offline pytest -q`. It passed 4,099 tests with one expected failure and five model tests deselected.

The orchestrator confirmed `uv run --offline ruff check .` passed and `openspec validate --all --strict` passed all 26 checks.

## Human verification

Only visual spacing and wrapping remain for the UI step. All eight planned checks have behavioral evidence. No ticket acceptance check requires a human verdict.

_Verifier: gsd-verifier_
