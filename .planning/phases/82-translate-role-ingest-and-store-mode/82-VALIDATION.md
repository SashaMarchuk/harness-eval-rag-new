---
phase: "82"
slug: translate-role-ingest-and-store-mode
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Translation ingest validation

Create the test file in the tracer. Run each row after its task. Keep the network disabled and use synthetic data.

| Task | Requirement | Scenario or check | Command |
| --- | --- | --- | --- |
| 82-01-01 | TRN-001, TRN-003 | Replayed translations and Original kept and searchable | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_ingest_replay tests/test_translation_ingest.py::test_original_kept_and_searchable` |
| 82-01-02 | TRN-001, TRN-003 | Bad reply, Short and English utterances and missing runtime | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_bad_reply tests/test_translation_ingest.py::test_short_and_english tests/test_translation_ingest.py::test_local_runtime tests/test_translation_ingest.py::test_unsupported_language tests/test_translation_ingest.py::test_explicit_provider` |
| 82-02-01 | TRN-007 | Interrupted ingest and failed retries | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_interrupted_ingest tests/test_translation_ingest.py::test_retry_failed tests/test_translation_ingest.py::test_cache_identity` |
| 82-02-02 | TRN-005, TRN-003 | Mode mismatch, legacy reads and mixed stores | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_mode_mismatch tests/test_translation_ingest.py::test_legacy_store tests/test_translation_ingest.py::test_mixed_stores tests/test_translation_ingest.py::test_collection_build` |
| 82-03-01 | TRN-001, TRN-003 | CPU lock and human review handoff | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_local_runtime` |
| 82-03-02 | TRN-001, TRN-003, TRN-005, TRN-007 | README, configuration parity and offline suite | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py::test_ingest_replay tests/test_translation_ingest.py::test_interrupted_ingest tests/test_translation_ingest.py::test_mode_mismatch` |
| 82-05-01 | TRN-003 | A stored language, translation or summary differs from the expected fixture. | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py -k "language or short or meeting or unsupported or original"` |
| 82-05-02 | TRN-001, TRN-003, TRN-005, TRN-007 | A split, cache, lifetime, rollback or progress assertion fails. | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_ingest.py tests/test_store.py` |
| 82-05-03 | TRN-001, TRN-003 | The cache is missing, a floor fails or audit evidence is incomplete. | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_translation_bench.py && HF_HUB_OFFLINE=1 uv run --offline python bench/language_detection.py` |
| 82-05-04 | TRN-003, TRN-007 | A command fails or the documentation disagrees with the checks. | `HF_HUB_OFFLINE=1 uv run --offline pytest && uv run --offline ruff check . && openspec validate --all --strict` |

Run the configuration test and full suite in the final plan. Run Ruff and strict OpenSpec validation. Review the manifest and lock through the human gate. Record results during execution.
