---
phase: 90-ticket-179-public-qmsum-benchmark
plan: "01"
status: complete
requirements-completed: [QLT-003]
---

# Public QMSum benchmark

The [audit](../../../docs/audit/qmsum.json) matches both local reports. Each scope covered 232 meetings and 1,576 queries. The split counts were 1,095 train, 237 val and 244 test. The benchmark preserves the span numbers in QLT-003 and maps zero to the first stored turn. It keeps placeholders for 115 empty turns.

| Embedder | Corpus recall@10 | Meeting recall@10 | Seconds |
|---|---:|---:|---:|
| Hash | 0.33957275803722503 | 0.8749471235194586 | 1811.21 |
| Cached model2vec | 0.36527072758037227 | 0.8879547377326565 | 2051.30 |

Both commands verified the three pinned files and printed attribution.

- `uv run python bench/qmsum.py --embedder hash --out .qmsum-hash`
- `uv run python bench/qmsum.py --embedder model2vec --out .qmsum-model2vec`

The [weekly job](../../../.github/workflows/qmsum.yml) command passed locally in 2,703 seconds. Check the first scheduled hosted run against the lead's 15-minute limit. If it exceeds that limit, propose a fixed sample for meeting scoring.

- `uv run --offline --locked python bench/qmsum.py --embedder hash --check docs/audit/qmsum.json` passed.
- `uv run --offline pytest -v tests/test_qmsum.py` passed all 23 tests.
- `uv run pytest` passed 3,825 tests with five deselected and one expected failure.
- `uv run ruff check .`, `openspec validate --all --strict` and `git diff --cached --check` passed.

The [README](../../../README.md#public-qmsum-benchmark) describes reproduction. The phase used the harness branch and in-process CLI calls with isolated configuration.
