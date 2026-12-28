"""Search the saved BM25 index (SRCH-001).

The requirement text lives in openspec/specs/search/spec.md.
"""

import json
import math
import re
import textwrap
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from mnv.diagnostics import Diagnostic
from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, tokenize
from mnv.path_checks import contained

MAX_RESULTS = 5
SNIPPET_CHARS = 160
NO_MATCH_MESSAGE = "no matches found"
# ING-002 display text for a missing speaker and a missing time. The data keeps null;
# only display code shows these strings.
UNKNOWN_SPEAKER = "Unknown"
NO_TIME = "--:--:--"
# C0 (U+0000-U+001F), DEL (U+007F) and C1 (U+0080-U+009F): exactly Unicode category Cc.
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


class SearchError(Exception):
    """A user-facing failure; the command prints the message and exits 1."""


@dataclass(frozen=True)
class Hit:
    meeting_id: str
    speaker: str | None
    start_seconds: int | None
    snippet: str
    score: float


def load_index(directory: Path = DEFAULT_INDEX_DIR) -> dict:
    """Read the saved index; a missing, unreadable or not-JSON file raises SearchError."""
    path = directory / INDEX_FILE
    try:
        return json.loads(contained(directory, path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SearchError(
            Diagnostic("no index at {}; build it first with: mnv index <folder>", path.as_posix())
        ) from None
    except OSError as exc:
        raise SearchError(Diagnostic("cannot read the index {}: {}", path.as_posix(), exc)) from exc
    except ValueError as exc:
        raise SearchError(
            Diagnostic("the index {} is damaged; rebuild it with: mnv index <folder>", path.as_posix())
        ) from exc


def search(index: dict, query: str, limit: int = MAX_RESULTS) -> list[Hit]:
    """Return the best matching chunks, best first, at most ``limit`` (default MAX_RESULTS)."""
    terms = dict.fromkeys(tokenize(query))
    k1 = index["params"]["k1"]
    b = index["params"]["b"]
    n = index["num_chunks"]
    avgdl = index["total_length"] / n
    chunks = index["chunks"]

    contributions: dict[int, list[float]] = defaultdict(list)
    for term in terms:
        posting = index["postings"].get(term)
        if not posting:
            continue
        df = len(posting)
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for chunk_index, tf in posting:
            dl = chunks[chunk_index]["length"]
            contributions[chunk_index].append(
                idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
            )

    scores = ((chunk_index, math.fsum(parts)) for chunk_index, parts in contributions.items())
    ranked = sorted(
        ((chunk_index, score) for chunk_index, score in scores if score > 0),
        key=lambda item: (-item[1], item[0]),
    )[:limit]
    hits = []
    for chunk_index, score in ranked:
        row = chunks[chunk_index]
        start = row["start_seconds"]
        hits.append(
            Hit(
                meeting_id=row["meeting_id"],
                speaker=row["speakers"][0],
                start_seconds=None if start is None else int(start),
                snippet=make_snippet(row["text"]),
                score=score,
            )
        )
    return hits


def format_time(seconds: int | None) -> str:
    """Format seconds as hh:mm:ss; hours are not capped. A missing time is NO_TIME (ING-002)."""
    if seconds is None:
        return NO_TIME
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def display_speaker(speaker: str | None) -> str:
    """The speaker as shown to a person: a missing speaker is UNKNOWN_SPEAKER (ING-002)."""
    return UNKNOWN_SPEAKER if speaker is None else speaker


def make_snippet(text: str) -> str:
    """The start of the chunk text, whitespace collapsed, cut at a word boundary."""
    return textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")


def strip_control_chars(text: str) -> str:
    """Replace each C0, DEL or C1 control character with one space."""
    return CONTROL_RE.sub(" ", text)


def format_hit(rank: int, hit: Hit) -> str:
    """The citation header, then the snippet on the next line."""
    meeting_id, speaker, snippet = (
        strip_control_chars(value)
        for value in (hit.meeting_id, display_speaker(hit.speaker), hit.snippet)
    )
    header = f"{rank}. {meeting_id}, {speaker}, {format_time(hit.start_seconds)}"
    return f"{header}\n   {snippet}"
