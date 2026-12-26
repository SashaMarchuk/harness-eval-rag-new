---
phase: 62-vector-store-audit
verified: 2026-12-26T13:48:15Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/62-vector-store-audit/62-01-PLAN.md", ".planning/phases/62-vector-store-audit/62-01-SUMMARY.md", "bench/candidates/embeddings/current.py", "bench/candidates/store/current.py", "bench/candidates/store/faiss.py", "bench/candidates/store/lancedb.py", "bench/candidates/store/usearch.py", "bench/compare.py", "bench/results/store/current.json", "bench/results/store/faiss.json", "bench/results/store/lancedb.json", "bench/results/store/usearch.json", "bench/run.py", "bench/store_common.py", "bench/test_store_bench.py", "docs/audit/store.md"]
covered_digest: "v4:sha256:616b48a110bb49b82ad2bc34378312079ce4bf4212917ea0a87dcee3eeff7731"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 5/5
  gaps_closed:
    - "Combined pytest collection after renaming the benchmark module."
  gaps_remaining: []
  regressions: []
---

# Phase 62 — Vector store audit

Re-verification of ticket 156 (vector store audit), plan 62-01. The roadmap lists no separate success criteria. All five plan checks passed. No new advisory findings.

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

- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline --locked pytest -q bench/test_store_bench.py::test_native_checks_metadata_before_opening_embedder` passed in 0.31 seconds.
- `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --locked pytest --collect-only -q tests bench` collected 2,695 tests with five deselected. Both store modules collected under distinct names.
- The worker ran `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --locked pytest -q bench`. All 22 passed in 33.41 seconds, including shard coverage.
- The worker ran `uv run --offline ruff check .` and `openspec validate --all --strict`. Both passed, including all 23 OpenSpec items.
- The worker's `uv run --offline pytest -q` exited 0. 2673 passed, 5 deselected in 370.45s (0:06:10)
- I ran `HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --locked --with usearch==2.26.6 python bench/run.py --area store --candidate usearch --set tests/eval/bench --json` and captured stdout in memory. The command exited 0. Every quality field matched the committed JSON exactly. Build took 1.639 s, p50 was 103.417 ms, p95 was 175.056 ms and peak RSS reached 277872640 bytes. Index and extras matched at 1894264 and 3699912 bytes.

The previous collection gap is closed.
