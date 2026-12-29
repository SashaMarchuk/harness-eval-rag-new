"""Shared tokenization and in-memory BM25 statistics for the offline demo."""

import re
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from mnv.chunking import Chunk
from mnv.ingest import Utterance, discover_files

K1 = 1.5
B = 0.75
TOKENIZER = "lower-unicode-alnum-v1"
FORMAT_VERSION = 2
DEFAULT_INDEX_DIR = Path("index")

# Tokens are runs of Unicode letters and digits; underscore and every other character
# separates tokens. This differs on purpose from the [0-9] timestamp rule in ingest.py:
# free text may hold non-English words, and an ASCII-only rule would drop them.
TOKEN_RE = re.compile(r"[^\W_]+")

TRANSCRIPT_SUFFIXES = {".txt", ".vtt"}


class IndexBuildError(Exception):
    """A user-facing failure while building an index."""


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def collect_transcripts(
    folder: Path, suffixes: Collection[str] = TRANSCRIPT_SUFFIXES, *, skipped: list[str] | None = None
) -> list[Path]:
    """List the transcripts at the top level of ``folder``, sorted by file name."""
    return discover_files(folder, lambda p: p.suffix in suffixes, skipped=skipped)


def build_index(
    meetings: Sequence[tuple[str, list[Chunk]]],
    titles: Mapping[str, str | None] | None = None,
    utterances: Mapping[str, Sequence[Utterance]] | None = None,
) -> dict:
    """Build the BM25 statistics over the chunks, keeping the given meeting order.

    ``titles`` and ``utterances`` are keyed by file name. Each meeting row stores the raw
    title (a string, None or "") and the utterances in reader order, unsorted.
    """
    titles = titles or {}
    utterances = utterances or {}
    meeting_rows = []
    chunk_rows = []
    postings: dict[str, list[list[int]]] = {}
    total_length = 0
    for file_name, chunks in meetings:
        meeting_rows.append(
            {
                "chunks": len(chunks),
                "file": file_name,
                "meeting_id": Path(file_name).stem,
                "title": titles.get(file_name),
                "utterances": [
                    {"speaker": u.speaker, "start_seconds": u.start_seconds, "text": u.text}
                    for u in utterances.get(file_name, [])
                ],
            }
        )
        for chunk in chunks:
            tokens = tokenize(chunk.text)
            chunk_index = len(chunk_rows)
            for term, tf in Counter(tokens).items():
                postings.setdefault(term, []).append([chunk_index, tf])
            chunk_rows.append(
                {
                    "length": len(tokens),
                    "meeting_id": chunk.meeting_id,
                    "speakers": list(chunk.speakers),
                    "start_seconds": chunk.start_seconds,
                    "text": chunk.text,
                }
            )
            total_length += len(tokens)
    return {
        "version": FORMAT_VERSION,
        "params": {"k1": K1, "b": B, "tokenizer": TOKENIZER},
        "num_meetings": len(meeting_rows),
        "num_chunks": len(chunk_rows),
        "total_length": total_length,
        "meetings": meeting_rows,
        "chunks": chunk_rows,
        "postings": postings,
    }
