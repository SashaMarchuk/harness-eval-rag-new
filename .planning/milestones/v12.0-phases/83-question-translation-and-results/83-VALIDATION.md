---
phase: 83
slug: question-translation-and-results
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 83 validation

Use the offline hash embedder and synthetic stores. Create each test file in its task before production changes. Run each row after its task and repeat all rows at closeout.

| Task | IDs | Check | Command |
|---|---|---|---|
| 83-01-01 | TRN-004, TRN-008 | Trace the Ukrainian question scenario | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_translation.py::test_ukrainian_find_json` |
| 83-01-02 | TRN-004, TRN-008 | Exercise language selection and fallback | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_translation.py tests/test_translation_ingest.py` |
| 83-02-01 | TRN-004, TRN-008 | Trace evidence through retrieval and show | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_bilingual_results.py tests/test_cli_show.py tests/test_cli_semantic.py tests/test_cli_find.py` |
| 83-02-02 | TRN-004, TRN-008 | Exercise MCP search and get | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_mcp.py tests/test_mcp_retrieval.py tests/test_mcp_search_payload.py tests/test_mcp_fetch_payload.py` |
| 83-03-01 | TRN-004, TRN-008 | Trace CLI and HTTP answers | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_answer.py tests/test_answer.py tests/test_cli_answer.py tests/test_http_answer.py` |
| 83-03-02 | TRN-004, TRN-008 | Check quote matching against cited utterances | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_bilingual_quotes.py tests/test_enrich_cli.py` |
| 83-04-01 | TRN-004, TRN-008 | Trace local web and HTTP search | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_web.py tests/test_api.py tests/test_web.py tests/test_cli_serve.py` |
| 83-04-02 | TRN-004, TRN-008 | Align the design and configuration and run the suite | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_config_docs.py` |

Run the Ukrainian question and MCP hit cases individually.

- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_translation.py::test_ukrainian_find_json`
- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_mcp.py::test_mcp_hit`

Record separate language counts for the two store setups in 83-01-02. Check the rendered page with synthetic text and retain the screenshot for PRC-001.

## Final checks

- `HF_HUB_OFFLINE=1 uv run --offline pytest`
- `uv run --offline ruff check .`
- `openspec validate --all --strict`
