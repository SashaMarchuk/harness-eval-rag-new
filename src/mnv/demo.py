"""Search the bundled meetings in a private, temporary workspace."""

from contextlib import closing
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import numpy as np

from mnv.chunking import chunk_utterances
from mnv.embeddings import ModelLoadError, get_embedder
from mnv.find import Filters, bm25_scores, hits_for_store, load_candidates, merge_hits
from mnv.index import build_index, collect_transcripts
from mnv.ingest import parse_transcript_bytes, read_bytes, read_transcript
from mnv.layers import DEFAULT_SETTINGS
from mnv.limits import DEFAULT_LIMITS
from mnv.search import display_speaker, format_time, make_snippet, search
from mnv.store import create_store_schema, insert_meeting
from mnv.terms import keyword_tokens

DEMO_SUFFIXES = (".txt", ".vtt", ".md")
QUESTION = "When is the launch date?"
SAMPLES = ("Launch review.txt", "Support sync.vtt", "Design review.txt")


def _keyword_hits(folder: Path):
    meetings = []
    titles = {}
    for path in collect_transcripts(folder, DEMO_SUFFIXES):
        transcript = read_transcript(path, meeting_id=path.stem)
        meetings.append((path.name, chunk_utterances(transcript.utterances, path.stem)))
        titles[path.stem] = transcript.title
    index = build_index(meetings)
    for hit in search(index, QUESTION, limit=3):
        yield titles[hit.meeting_id], hit.speaker, hit.start_seconds, hit.snippet


def _hybrid_hits(folder: Path, embedder):
    # Keep the loaded model for the query so a store reopen cannot trigger another load.
    with closing(duckdb.connect(str(folder.parent / "demo.duckdb"))) as conn:
        create_store_schema(conn, embedder, None)
        for path in collect_transcripts(folder, DEMO_SUFFIXES):
            raw = read_bytes(path, DEFAULT_LIMITS)
            insert_meeting(
                conn, path.stem, parse_transcript_bytes(raw, filename=path.name, meeting_id=path.stem),
                source_file=path.name, digest=sha256(raw).hexdigest(),
                embedder=embedder, settings=DEFAULT_SETTINGS,
            )
        filters = Filters()
        loaded = load_candidates(conn, filters)
        scores = bm25_scores(conn, keyword_tokens(QUESTION), filters)
        query = embedder.embed_query(QUESTION)
        candidates = {key: item for key, (item, _) in loaded.items()}
        keyword = {key: scores[key] for key in candidates if key in scores}
        vector = {key: float(np.dot(embedding, query)) for key, (_, embedding) in loaded.items()}
        hits = hits_for_store("demo", candidates, keyword, vector)
    for hit in merge_hits(hits, limit=3):
        yield hit.title, hit.speakers[0], hit.start_seconds, make_snippet(hit.text)


def run_demo(*, download: bool) -> int:
    with TemporaryDirectory() as directory:
        folder = Path(directory) / "meetings"
        folder.mkdir()
        samples = files("mnv").joinpath("demo_data")
        for name in SAMPLES:
            (folder / name).write_bytes(read_bytes(samples.joinpath(name), DEFAULT_LIMITS))

        try:
            embedder = get_embedder("model2vec", quiet=True, local_files_only=not download)
        except ModelLoadError:
            print("Model unavailable. Using keyword search only.")
            results = _keyword_hits(folder)
        else:
            results = _hybrid_hits(folder, embedder)

        print(QUESTION)
        for title, speaker, seconds, snippet in results:
            timestamp = format_time(seconds).removeprefix("00:")
            print(f"{title} | {display_speaker(speaker)} | {timestamp}")
            print(snippet)

    print('Try next:\nmnv ingest data\nmnv find "billing"\nmnv serve')
    return 0
