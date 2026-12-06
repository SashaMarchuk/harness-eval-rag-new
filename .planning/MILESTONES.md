# Milestones

## v1.0 Search core (Shipped: 2026-12-06)

**Phases completed:** 8 phases, 10 plans, 19 tasks

**Key accomplishments:**
- Stdlib `.txt` transcript reader (`mnv.ingest`) returning frozen `Utterance`/`Transcript` dataclasses, with a linear-time line regex and 16 tests including the real `data/` files.
- Stdlib-only `chunk_utterances` that groups utterances into chunks of at most 120 whitespace-split words, keeps utterances whole, and records meeting id, unique speakers, first start time and text.
- WebVTT reader (`parse_vtt`, `read_vtt`) in stdlib Python: speaker from the `<v Name>` tag or `Unknown`, truncated cue start, same `Transcript` shape as the `.txt` reader.
- Thirteen tests now pin the IDX-001 index: hand-computed BM25 statistics, the Unicode tokenizer, file selection, and byte-identical output across runs, hash seeds, folder spellings, rebuilds and listing orders. `src/mnv/index.py` needed no fix.
- Every expected failure of `mnv index` now ends with exit 1 and one `mnv: error:` line before anything is written, so an existing index is never damaged. The installed `mnv` console command runs `mnv index data` end to end.
- `chunk_utterances` now skips empty and whitespace-only utterances with one `str.strip()` guard, proved by 13 synthetic tests and a scenario test on the real weekly sync file.

---
