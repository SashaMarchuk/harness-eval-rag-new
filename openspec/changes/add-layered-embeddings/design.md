# Design: layered embeddings

## Context
The project reads `.txt` and `.vtt` transcripts (ING-001, ING-002) and searches them with BM25 (IDX-001, SRCH-001). The sample corpus is small: 3 meetings, 28 utterances, 449 words. ING-003 chunks hold up to 120 words, so a whole sample meeting fits in 2 chunks. That is too coarse for a bottom layer. Layer 1 is therefore one utterance, not one ING-003 chunk.

All facts below about packages were checked on 2026-12-09 at the source named. "Probe" means a script run on macOS with Python 3.11 against the named version.

## Decisions

### D1. Three layers: utterance, topic segment, meeting
- Layer 1, utterance: the most exact citation (speaker and second).
- Layer 2, topic segment: answers "what was said about X" with the whole exchange.
- Layer 3, meeting: answers "which meeting was about X" and carries metadata (title, date, participants).
- Links: utterance -> segment -> meeting, and the reverse lists (`utterance_ids`, `segment_ids`), so a reader can widen or narrow the context.

This is the same idea as small-to-big or parent-document retrieval: find a small precise item, then widen to its parent. Generic RAG libraries split by fixed token counts (for example 128/512/2048 tokens). That split is unverified here and was not chosen: a meeting already has natural units (a speaker turn, a topic, the meeting). We kept the split from the request, because no checked source showed a clearly better standard split for meeting transcripts.

### D2. Embeddings: model2vec with `minishlab/potion-base-8M`, pinned
- Source: https://pypi.org/project/model2vec/ — version 0.12.1, released 2026-12-05, MIT. GitHub: https://github.com/MinishLab/model2vec (MIT, last push 2026-12-08).
- Model: https://huggingface.co/minishlab/potion-base-8M — licence MIT, revision `bf8b056651a2c21b8d2565580b8569da283cab23` (last modified 2026-03-27). `model.safetensors` is 30.2 MB. The model has 256 dimensions.
- Runtime dependencies (PyPI metadata): numpy, safetensors, tokenizers, huggingface-hub, model2vec-rs, jinja2, tqdm. No torch. Linux x86_64 wheels exist for Python 3.11 for model2vec-rs 0.6.0, tokenizers 0.23.3 and safetensors 0.8.0 (PyPI file lists).
- Probe: `StaticModel.from_pretrained` has no `revision` argument, and `force_download` defaults to `True`. So the code pins the revision with `huggingface_hub.snapshot_download(repo_id, revision=<sha>, allow_patterns=["config.json", "model.safetensors", "tokenizer.json", "modules.json"])`, then calls `StaticModel.from_pretrained(<local path>, force_download=False)`. With `HF_HUB_OFFLINE=1` and a warm cache, this loads; with a cold cache, it raises `LocalEntryNotFoundError`.
- Probe: `"customers were charged twice"` vs `"billing bug refund"` has cosine 0.43; vs `"hiring a designer"` it has 0.08.

Rejected:
- **fastembed** (https://pypi.org/project/fastembed/, 0.9.1, 2026-10-24, Apache-2.0). Good quality, but it pulls onnxruntime (a 28 MB Linux wheel), pillow, loguru, requests and mmh3. Its default model is `BAAI/bge-small-en-v1.5` (`fastembed/text/text_embedding.py`), listed at 0.067 GB in `fastembed/text/onnx_embedding.py`, against 30 MB for potion-base-8M. More weight for a small local tool, with no need shown on this corpus.
- **sentence-transformers** (https://pypi.org/project/sentence-transformers/, 6.3.0, 2026-11-11, Apache-2.0). Its PyPI metadata requires `torch>=2.2`, `transformers`, `scikit-learn` and `scipy`. That is too heavy for CI and for a laptop install.
- `minishlab/potion-retrieval-32M` (MIT, https://huggingface.co/minishlab/potion-retrieval-32M): tuned for retrieval, but its `model.safetensors` is 129 MB, about 4 times larger. Keep it as a later option; it is not measured here.

### D3. Tests and CI: a deterministic `hash` embedder
Tests must pass with no network (AGENTS.md rule, CI-001). A real model in CI would need a download from Hugging Face on every cold run. So:
- The `hash` embedder (feature hashing over the existing tokenizer, fixed stop words, sha256) is exact and has no files. It is good enough to test the pipeline. Probe on the sample data with the 20 questions of EVAL-001 (milestone 5): utterance hit@5 0.80, segment hit@3 0.90.
- The same probe with potion-base-8M gives 0.95 and 1.00. The real model clearly helps.
- `conftest.py` sets `MNV_EMBEDDER=hash` and `HF_HUB_OFFLINE=1` for every test that is not marked `model`. Tests marked `model` may download the model. The "model cannot be loaded" test also points `HF_HOME` at an empty temporary folder, so a warm cache on the machine cannot hide the error. `pyproject.toml` adds `-m "not model"` to the pytest options, so `uv run pytest` and CI never load the model. Run them with `uv run pytest -m model` on a machine with network access. This is a deliberate opt-in, not a skip: the marker and the command are documented in README.md.
- The hash embedder's tokenizer is `mnv.index.tokenize`, so it changes only when BM25 changes. Its name has a version (`hash-256-v1`).

### D4. Store: one DuckDB file
- Source: https://pypi.org/project/duckdb/ — 2.0.1, released 2026-11-20, MIT. GitHub https://github.com/duckdb/duckdb (MIT, last push 2026-12-08). Linux x86_64 wheel for cp311: 25 MB.
- Vectors are `FLOAT[256]` columns. Scoring uses the core function `array_cosine_similarity`, or a dot product in numpy (vectors have unit length). Probe: `array_cosine_similarity` works in core DuckDB 2.0.1 with no extension.
- The VSS (HNSW) extension is not used. `INSTALL vss` downloads it from the network. Probe: ranking 5,000 vectors of 256 floats with numpy takes about 0.1 ms.
- Why DuckDB: milestone 5 lets an agent write SQL. DuckDB gives full SQL, arrays, a read-only mode and a switch that blocks file access (probed; see the milestone 5 design). One file is easy to delete and rebuild.

Rejected:
- **LanceDB** (https://pypi.org/project/lancedb/, 0.42.1, 2026-11-30, Apache-2.0). Good vector store, but it pulls pyarrow, pydantic and lance-namespace. Its query surface is a vector search plus filter expressions, not general SQL. Whether its SQL support could replace DuckDB for milestone 5 was not verified.
- **sqlite-vec** (https://pypi.org/project/sqlite-vec/, 0.1.9, 2026-03-31, MIT/Apache-2.0). Its README says: "sqlite-vec is a pre-v1, so expect breaking changes!". It also needs a Python whose sqlite3 can load extensions. On macOS, some Python builds cannot; this is unverified on this project's machines.
- **Chroma** (https://pypi.org/project/chromadb/, 1.5.9, 2026-05-05, Apache-2.0). It pulls onnxruntime, grpcio, kubernetes and opentelemetry, and has no SQL.
- **Qdrant local mode** (https://pypi.org/project/qdrant-client/, 1.20.0, 2026-10-22, Apache-2.0). It has no SQL, and milestone 5 would need a custom JSON query language.

### D5. Segmentation: embedding-similarity breakpoints, own code
The algorithm in LAY-002 compares the mean embedding of up to 2 utterances before and after each gap. It cuts at the gaps that are clearly less similar than the average (mean minus half a standard deviation), with segments of at least 3 and at most 12 utterances. It is about 40 lines of numpy and fully deterministic. The steps are fixed in the spec so that tests can pin the exact output. Probe: float32 and float64 give the same boundaries and summaries on the sample data; the closest gap score is 0.008 from its threshold, and the 3rd and 4th summary scores differ by 0.01. The rule that splits segments over 12 utterances was not prototyped, and no sample meeting reaches it; its test needs a synthetic meeting of at least 13 utterances.

Probe on the weekly sync: potion-base-8M cuts at 00:02:10 (billing) and 00:03:40 (hiring), which are the true topic changes. The hash embedder cuts at 00:02:35 and 00:03:40.

Rejected: **nltk TextTiling** (https://pypi.org/project/nltk/, 3.10.4, 2026-10-21, Apache-2.0). Its default stop words come from the NLTK stopwords corpus (`nltk/tokenize/texttiling.py`), which is downloaded separately. It is also designed for long, paragraph-based texts, and our meetings have 6 to 13 turns.

### D6. Summary: extractive, centroid-based
The summary is the 3 utterances closest to the meeting's mean embedding, in time order. No model and no key are needed, and the output is deterministic. TextRank needs a graph library or its own code. Whether it would give a better summary on 6 to 13 utterances is unverified. An LLM summary is out of scope (no API keys). The summary code is one function, so a later change can swap it.

### D7. A new command, not a changed one
`mnv index` and its tests pin exact output (`meetings: 3`, `chunks: 4`). The layers go into a new command, `mnv ingest`, with its own store file. IDX-001 does not change. `mnv ingest` takes one file or a folder, which matches "the system takes a transcript".

### D8. Idempotence
A meeting is keyed by its meeting id and the SHA-256 of its file. Unchanged means no write at all. Changed means a delete and insert of that meeting's rows in one transaction. The store records its embedder name and dimension. Mixing embedders would make scores meaningless, so a mismatch is an error, both on ingest (STO-002) and on query (SEM-001 uses the store's embedder).

## Risks
- **First real run needs a network.** The model download (30 MB) happens once. When offline, the command fails clearly (EMB-001) instead of falling back silently.
- **Hash-embedder results are not real quality.** CI checks correctness and determinism; quality is checked with `pytest -m model` and the EVAL-001 numbers (milestone 5).
- **numpy and Python 3.11.** numpy 2.5.5 needs Python 3.12 or later (PyPI metadata). uv resolves an older 2.x for 3.11 (2.4.6 in the probe). No action is needed.
