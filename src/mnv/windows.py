"""Turn windows over utterance records (LAY-004, LAY-005) and the layer settings (LAY-006).

The requirement text is in
openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from mnv.index import tokenize


@dataclass(frozen=True)
class LayerSettings:
    """The one home of the spec defaults of the `layers.*` settings (LAY-004, LAY-006)."""

    window_max_tokens: int = 200
    overlap_max_tokens: int = 60
    segment_max_windows: int = 15


class Record(NamedTuple):
    """One kept utterance; `index` is its 0-based position in record order."""

    index: int
    speaker: str | None
    text: str


class Window(NamedTuple):
    """The record indexes of one window, in order, and its text without header."""

    records: tuple[int, ...]
    text: str


# Chinese, Japanese and Korean code points; each counts as one token (LAY-004).
_CJK_RANGES = (
    (0x1100, 0x11FF),  # Hangul Jamo
    (0x3040, 0x309F),  # Hiragana
    (0x30A0, 0x30FF),  # Katakana
    (0x3130, 0x318F),  # Hangul Compatibility Jamo
    (0x31F0, 0x31FF),  # Katakana Phonetic Extensions
    (0x3400, 0x4DBF),  # Han, Extension A
    (0x4E00, 0x9FFF),  # Han, Unified Ideographs
    (0xA960, 0xA97F),  # Hangul Jamo Extended-A
    (0xAC00, 0xD7AF),  # Hangul Syllables
    (0xD7B0, 0xD7FF),  # Hangul Jamo Extended-B
    (0xF900, 0xFAFF),  # Han, Compatibility Ideographs
    (0xFF65, 0xFF9F),  # Halfwidth Katakana
    (0x20000, 0x2FA1F),  # Han, Extensions B and later, Compatibility Supplement
)


def _is_cjk(char: str) -> bool:
    point = ord(char)
    return any(low <= point <= high for low, high in _CJK_RANGES)


def token_count(text: str) -> int:
    """Count `tokenize` elements; inside a token each CJK character counts as one.

    A run of non-CJK characters inside a token counts as one, so `漢字かなabc漢` counts 6.
    """
    count = 0
    for token in tokenize(text):
        in_run = False
        for char in token:
            if _is_cjk(char):
                count += 1
                in_run = False
            elif not in_run:
                count += 1
                in_run = True
    return count


def unit_text(speaker: str | None, text: str) -> str:
    """Render one utterance in a window: `Name: text` for a known speaker (LAY-005)."""
    return f"{speaker}: {text}" if speaker is not None else text


def _turns(records: Sequence[Record]) -> list[list[Record]]:
    """Split records into maximal runs of one known speaker; a speakerless record is a turn."""
    turns: list[list[Record]] = []
    for record in records:
        if turns and record.speaker is not None and turns[-1][-1].speaker == record.speaker:
            turns[-1].append(record)
        else:
            turns.append([record])
    return turns


def _window(turns: Iterable[list[Record]]) -> Window:
    members = [record for turn in turns for record in turn]
    return Window(
        tuple(record.index for record in members),
        " ".join(unit_text(record.speaker, record.text) for record in members),
    )


def build_windows(
    records: Sequence[Record], *, max_tokens: int, overlap_max_tokens: int
) -> list[Window]:
    """Build windows greedily from whole turns (LAY-004).

    A turn's cost is the token count of its window text, so `Name: ` prefixes count.
    The next window starts with the closed window's last turn only when the closed window
    has two or more turns, that turn costs at most `overlap_max_tokens`, and it fits the
    budget together with the next turn.
    """
    turns = _turns(records)
    costs = [token_count(_window([turn]).text) for turn in turns]
    windows: list[Window] = []
    current: list[int] = []
    k = 0
    while k < len(turns):
        if costs[k] > max_tokens:
            # A turn over the budget is one window of its own, with no overlap after it.
            if current:
                windows.append(_window(turns[j] for j in current))
                current = []
            windows.append(_window([turns[k]]))
            k += 1
            continue
        if sum(costs[j] for j in current) + costs[k] <= max_tokens:
            current.append(k)
            k += 1
            continue
        windows.append(_window(turns[j] for j in current))
        last = current[-1]
        overlap = (
            len(current) >= 2
            and costs[last] <= overlap_max_tokens
            and costs[last] + costs[k] <= max_tokens
        )
        current = [last] if overlap else []
    if current:
        windows.append(_window(turns[j] for j in current))
    return windows


def window_header(title: str, date: str | None, speakers: Iterable[str | None]) -> str:
    """Return `<title> | <date or "no date"> | <known speakers joined with ", ">` (LAY-005)."""
    known = [speaker for speaker in speakers if speaker is not None]
    return f"{title} | {date or 'no date'} | {', '.join(known)}"
