---
phase: 21-embeddings
depth: standard
files_reviewed: 10
files_reviewed_list:
  - AGENTS.md
  - README.md
  - openspec/config.yaml
  - pyproject.toml
  - src/mnv/embeddings.py
  - tests/conftest.py
  - tests/test_console_script.py
  - tests/test_embeddings.py
  - tests/test_embeddings_model.py
  - uv.lock
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
status: clean
---

# Phase 21 code review

Reviewed execution commits a44e4d7 and 64a0721 against the embeddings delta, design D2/D3, and both phase plans. No open findings.

The hash backend uses the shared tokenizer, specified stop words and signed SHA-256 coordinates. The tests check a fixed vector, repeated tokens, empty inputs and cross-process equality. The model loader passes the exact revision and four-file allowlist to snapshot_download and passes the resulting directory to StaticModel with force_download=False. Both loader failure paths preserve the cause and surface the single-line model error. The batch adapter retains tokenless rows and input order.

The default test selection excludes the real ranking test. The AGENTS.md rule matches the proposal verbatim. The README and OpenSpec context describe the runtime and offline test policy. Phase 24 owns ingest CLI integration under ticket 47.

## Gate results

With network access denied, uv lock --check and uv sync --locked passed, Ruff passed, and the default suite reported 451 passed and 1 deselected. The initially empty Hugging Face cache remained empty. With the existing pinned snapshot and the same network restriction, the explicit model run reported 1 passed and 451 deselected.
