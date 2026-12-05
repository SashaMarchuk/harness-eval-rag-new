"""Build and save a BM25 index (IDX-001).

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""

import json
import os
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from mnv.chunking import Chunk, chunk_utterances
from mnv.ingest import read_txt, read_vtt

K1 = 1.5
B = 0.75
TOKENIZER = "lower-unicode-alnum-v1"
FORMAT_VERSION = 1
INDEX_FILE = "index.json"
DEFAULT_INDEX_DIR = Path("index")

# Tokens are runs of Unicode letters and digits; underscore and every other character
# separates tokens. This differs on purpose from the [0-9] timestamp rule in ingest.py:
# free text may hold non-English words, and an ASCII-only rule would drop them.
TOKEN_RE = re.compile(r"[^\W_]+")

READERS = {
    ".txt": read_txt,
    ".vtt": read_vtt,
}


class IndexBuildError(Exception):
    """A user-facing failure; the command prints the message and exits 1."""


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def collect_transcripts(folder: Path) -> list[Path]:
    """List the transcripts at the top level of ``folder``, sorted by file name."""
    paths = [p for p in folder.iterdir() if p.suffix in READERS and p.is_file()]
    return sorted(paths, key=lambda p: p.name)


def build_index(meetings: Sequence[tuple[str, list[Chunk]]]) -> dict:
    """Build the BM25 statistics over the chunks, keeping the given meeting order."""
    meeting_rows = []
    chunk_rows = []
    postings: dict[str, list[list[int]]] = {}
    total_length = 0
    for file_name, chunks in meetings:
        meeting_rows.append(
            {"chunks": len(chunks), "file": file_name, "meeting_id": Path(file_name).stem}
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


def serialize(index: dict) -> bytes:
    text = json.dumps(
        index, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return (text + "\n").encode("utf-8")


def save_index(index: dict, directory: Path) -> Path:
    """Write the index atomically: a fixed temp name in the same folder, then a swap."""
    target = directory / INDEX_FILE
    temp = directory / (INDEX_FILE + ".tmp")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        temp.write_bytes(serialize(index))
        os.replace(temp, target)
    except OSError as exc:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            # The temp path can be unusable, for example when the folder is a regular file.
            pass
        raise IndexBuildError(f"cannot save the index in {directory}: {exc}") from exc
    return target


def index_folder(
    folder: str | os.PathLike[str], out_dir: str | os.PathLike[str] = DEFAULT_INDEX_DIR
) -> dict:
    """Read, chunk and index every transcript in ``folder``, then save the index.

    Every expected failure raises IndexBuildError before anything is written, so a failed
    build never changes an existing index. Messages name files and folders, never
    transcript text.
    """
    folder = Path(folder)
    if not folder.is_dir():
        raise IndexBuildError(f"not a folder: {folder}")
    paths = collect_transcripts(folder)
    if not paths:
        raise IndexBuildError(f"no .txt or .vtt transcripts in {folder}")

    # The meeting id is the file name without extension (ING-003), so it must be unique.
    seen: dict[str, str] = {}
    for path in paths:
        if path.stem in seen:
            raise IndexBuildError(
                f"two transcripts have the meeting id {path.stem}: "
                f"{seen[path.stem]} and {path.name}"
            )
        seen[path.stem] = path.name

    collected = []
    for path in paths:
        try:
            transcript = READERS[path.suffix](path)
        except (OSError, UnicodeDecodeError) as exc:
            raise IndexBuildError(f"cannot read {path.name}: {exc}") from exc
        chunks = chunk_utterances(transcript.utterances, path.stem)
        # The bare file name keeps the bytes independent of how the folder was spelled.
        collected.append((path.name, chunks))
    index = build_index(collected)
    if index["num_chunks"] == 0:
        raise IndexBuildError(f"no utterances found in the transcripts in {folder}")
    save_index(index, Path(out_dir))
    return index
