---
phase: 62-vector-store-audit
verified: 2026-12-26T13:19:51Z
status: gaps_found
score: 5/5 must-haves verified
covered_files: [".planning/phases/62-vector-store-audit/62-01-PLAN.md", ".planning/phases/62-vector-store-audit/62-01-SUMMARY.md", "bench/candidates/embeddings/current.py", "bench/candidates/store/current.py", "bench/candidates/store/faiss.py", "bench/candidates/store/lancedb.py", "bench/candidates/store/usearch.py", "bench/compare.py", "bench/results/store/current.json", "bench/results/store/faiss.json", "bench/results/store/lancedb.json", "bench/results/store/usearch.json", "bench/run.py", "bench/store_common.py", "bench/test_store.py", "docs/audit/store.md"]
covered_digest: "v4:sha256:430c32e257fa13fbe90006de65642bf135bdc9d63836bea780840450a2e17386"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Offline pytest collection"
    status: failed
    reason: "Both test_store.py files resolve to the same module name."
    artifacts:
      - path: bench/test_store.py
        issue: "Import file mismatch with tests/test_store.py."
    missing:
      - "Distinct module names and a passing combined suite."
---

# Phase 62 — Vector store audit

Initial verification of ticket 156 (vector store audit), plan 62-01. The roadmap lists no separate success criteria. The five plan checks passed. The ticket's offline test check failed.

## Evidence

| Check | Status | Observations |
| --- | --- | --- |
| BEN-004 (area audits), group 5 | Verified | `docs/audit/store.md` lines 5–14 identify DuckDB, Faiss CPU, LanceDB and USearch with licenses, versions, source links and Windows wheels. The report records the machine, date, CPU inference settings and cached revision. It explains the lack of Windows execution and the switch from SQLite-vec to Faiss. Git tracks four JSON reports under `bench/results/store/`. |
| BEN-003 (benchmark runner), measurements | Verified | I checked each value in the quality and cost tables against the JSON at the displayed precision. The overall row and five tags match for all four stores. All 24 cost cells match. `bench/run.py` lines 65–92 time the build and each query, compute percentiles and collect peak RSS, disk and installed bytes. |
| BEN-001 (benchmark set) and EVAL-003 (retrieval metrics) | Verified | The 240 question IDs match `tests/eval/bench/retrieval-gold.jsonl`. All four reports agree exactly on every field outside costs, including all four scores per question, zero exclusions and all aggregates. The audit records zero ordered hit differences. |
| BEN-003 (benchmark runner), comparisons | Verified | Each `uv run python bench/compare.py bench/results/store/current.json bench/results/store/<candidate>.json` result matched the corresponding block in the audit for faiss, lancedb and usearch. The code pairs by question ID and uses seed 0, 10,000 draws and percentiles 2.5 and 97.5. |
| D4 (decision rule) | Verified | Each recall@5 interval was [0, 0]. The largest eligible saving was USearch p95 at 13.71%. The baseline had zero extra bytes, so the relative install change was undefined. Disk savings fall outside D4. The evidence supports keeping DuckDB. |

## Artifacts and wiring

The GSD artifact check passed 3/3 for the reference adapter, baseline JSON and audit. The static link check found the comparison argument. It missed the dynamic import. I traced `bench/run.py` lines 30 and 52–56 to `candidates/store/current.py` and its re-export of the production adapter. Lines 67 and 73 invoke build and query. The reference uses `mnv.find` with dot products at `src/mnv/find.py:450`.

The three adapters share ingestion, query embedding, keyword search and fusion in `bench/store_common.py`. Faiss uses IndexFlatIP, LanceDB uses a dot scan and USearch requests exact float32 search. The native scores feed the project's ranking and span mapping. The runner scores those spans against gold and writes the values used by the comparison.

D3 (isolated candidates) and D5 (offline measurements) passed. The documented commands use pinned extras through `uv run --with`. The diff from the classification commit shows no changes to `src/mnv`, `pyproject.toml` or `uv.lock`. The tests use hash embeddings and the default pytest selection excludes model tests. No unresolved debt markers or phase probes surfaced.

## Execution checks

- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline --locked pytest -q bench/test_store.py::test_native_checks_metadata_before_opening_embedder` passed in 3.32 seconds. The metadata mismatch stopped the query before opening the embedder.
- `uv run --locked ruff check .` passed.
- `openspec validate --all --strict` passed all 23 items.
- `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --locked pytest -q` passed 2673 tests with five model tests deselected in 404.47 seconds.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash UV_OFFLINE=1 uv run --locked pytest -q bench` yielded 21 passes and one failure in `bench/test_ci.py::test_shard_coverage`. The command `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --locked pytest --collect-only -q tests bench` exited 2. Both test files import as `test_store`, blocking combined collection. The default suite passed separately.
- The documented USearch command (audit line 54, output redirected to a temporary file) matched every quality field. The rerun measured 2.081 s build, 97.578 ms p50, 147.626 ms p95 and 275513344 bytes peak RSS. Index and extras matched at 1894264 and 3699912 bytes.

The combined suite cannot collect the new store tests alongside the existing store tests. No human decision is needed.
