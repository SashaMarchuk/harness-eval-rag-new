"""Build and save a BM25 index (IDX-001).

The requirement text lives in openspec/specs/index/spec.md.
"""

import json
import os
import re
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile

from mnv.chunking import Chunk, chunk_utterances
from mnv.diagnostics import Diagnostic
from mnv.ingest import (
    EmptyTranscriptError,
    ReaderRefusal,
    Utterance,
    discover_files,
    read_transcript,
    skipped_names,
)
from mnv.limits import DEFAULT_LIMITS, Limits
from mnv.path_checks import PathError, child

K1 = 1.5
B = 0.75
TOKENIZER = "lower-unicode-alnum-v1"
FORMAT_VERSION = 2
INDEX_FILE = "index.json"
DEFAULT_INDEX_DIR = Path("index")

# Tokens are runs of Unicode letters and digits; underscore and every other character
# separates tokens. This differs on purpose from the [0-9] timestamp rule in ingest.py:
# free text may hold non-English words, and an ASCII-only rule would drop them.
TOKEN_RE = re.compile(r"[^\W_]+")

TRANSCRIPT_SUFFIXES = {".txt", ".vtt"}


class IndexBuildError(Exception):
    """A user-facing failure; the command prints the message and exits 1."""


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
    title (a string, None or "") and the utterances in reader order, unsorted (API-002).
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


def serialize(index: dict) -> bytes:
    text = json.dumps(
        index, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return (text + "\n").encode("utf-8")


def save_index(index: dict, directory: Path) -> Path:
    """Write the index atomically using a private staging file in the destination."""
    try:
        contents = serialize(index)
    except (TypeError, ValueError) as exc:
        raise IndexBuildError(Diagnostic("cannot encode the index for {}", directory)) from exc

    try:
        target = child(directory, INDEX_FILE)
    except PathError as exc:
        raise IndexBuildError(Diagnostic("cannot save the index in {}: {}", directory, exc)) from exc
    temp = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=directory, prefix=f".{INDEX_FILE}.", delete=False) as staged:
            temp = Path(staged.name)
            staged.write(contents)
        os.replace(temp, target)
        temp = None
    except OSError as exc:
        raise IndexBuildError(Diagnostic("cannot save the index in {}: {}", directory, exc)) from exc
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                # Preserve the original write or replace error if cleanup also fails.
                pass
    return target


def index_folder(
    folder: str | os.PathLike[str],
    out_dir: str | os.PathLike[str] = DEFAULT_INDEX_DIR,
    skipped: list[str] | None = None,
    *,
    suffixes: Collection[str] = TRANSCRIPT_SUFFIXES,
    limits: Limits = DEFAULT_LIMITS,
) -> dict:
    """Read, chunk and index every transcript in ``folder``, then save the index.

    Expected failures raise IndexBuildError. The saved index is replaced only after a
    complete build, and error messages name files and folders without transcript text.
    """
    folder = Path(folder)
    if skipped is None:
        skipped = []
    try:
        if not folder.is_dir():
            raise IndexBuildError(Diagnostic("not a folder: {}", folder))
        paths = collect_transcripts(folder, suffixes, skipped=skipped)
    except OSError as exc:
        raise IndexBuildError(Diagnostic("cannot list transcripts in {}: {}", folder, exc)) from exc
    if not paths:
        if skipped:
            raise IndexBuildError(
                Diagnostic("no .txt or .vtt transcripts in {}. skipped: {}", folder, skipped_names(skipped))
            )
        raise IndexBuildError(Diagnostic("no .txt or .vtt transcripts in {}", folder))

    # The meeting id is the file name without extension (ING-003), so it must be unique.
    seen: dict[str, str] = {}
    for path in paths:
        if path.stem in seen:
            raise IndexBuildError(
                Diagnostic("two transcripts have the meeting id {}: {} and {}", path.stem, seen[path.stem], path.name)
            )
        seen[path.stem] = path.name

    collected = []
    titles: dict[str, str | None] = {}
    utterances: dict[str, list[Utterance]] = {}
    for path in paths:
        try:
            # The meeting id is the file stem (ING-003); it is also the SRC-008 fallback title.
            transcript = read_transcript(path, meeting_id=path.stem, limits=limits)
        except ReaderRefusal:
            raise
        except EmptyTranscriptError as exc:
            # SRC-009: zero utterances is an error, not an empty meeting (35-D07).
            raise IndexBuildError(Diagnostic("cannot read {}: no utterances", path.name)) from exc
        except OSError as exc:
            raise IndexBuildError(Diagnostic("cannot read {}: {}", path.name, exc)) from exc
        except ValueError as exc:
            raise IndexBuildError(Diagnostic("cannot read {}: invalid transcript data", path.name)) from exc
        chunks = chunk_utterances(transcript.utterances, path.stem)
        # The bare file name keeps the bytes independent of how the folder was spelled.
        collected.append((path.name, chunks))
        titles[path.name] = transcript.title
        utterances[path.name] = transcript.utterances
    index = build_index(collected, titles, utterances)
    if index["num_chunks"] == 0:
        raise IndexBuildError(Diagnostic("no utterances found in the transcripts in {}", folder))
    save_index(index, Path(out_dir))
    if skipped:
        index["skipped"] = skipped
    return index
