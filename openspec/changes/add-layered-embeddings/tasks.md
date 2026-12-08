# Tasks
Built through GSD; see `.planning/`.
- [ ] Rule change: AGENTS.md rule text from proposal.md; README.md and `openspec/config.yaml` context line updated
- [ ] Dependencies `duckdb`, `model2vec`, `numpy`; pytest marker `model` excluded by default; `conftest.py` sets `MNV_EMBEDDER=hash` and `HF_HUB_OFFLINE=1` for tests not marked `model`
- [ ] EMB-001, EMB-002
- [ ] LAY-001, LAY-002, LAY-003
- [ ] STO-001, STO-002
- [ ] SEM-001
- [ ] Run `uv run pytest -m model` once on a machine with network access and paste the result into the PR description
