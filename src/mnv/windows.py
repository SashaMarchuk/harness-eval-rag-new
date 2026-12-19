"""Turn windows over utterance records (LAY-004, LAY-005) and the layer settings (LAY-006).

The requirement text is in
openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
"""

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import accumulate, pairwise
from typing import NamedTuple

from mnv.index import TOKEN_RE, tokenize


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


class _Word(NamedTuple):
    """One word (or one part of a cut word) of a long turn, with its provenance."""

    text: str
    cost: int
    turn_record: int  # position of its record inside the turn
    glued: bool  # a later part of a cut word: joins the previous part with no space


# A word costing more tokens than this is cut into one-token parts, so that no piece ends far
# past its target and the n + 1 recompute stops after a few steps (T-38-09).
_MAX_WORD_TOKENS = 16


def _token_parts(word: str) -> list[str]:
    """Cut a word before each token unit: each CJK character, each non-CJK run of a token.

    The parts are slices of the word, so joining them gives the word back unchanged.
    """
    starts = []
    for match in TOKEN_RE.finditer(word):
        in_run = False
        for offset, char in enumerate(match.group(), match.start()):
            if _is_cjk(char):
                starts.append(offset)
                in_run = False
            elif not in_run:
                starts.append(offset)
                in_run = True
    cuts = [0, *starts[1:], len(word)]
    return [word[start:end] for start, end in pairwise(cuts)]


def _split_turn(turn: list[Record], max_tokens: int) -> list[Window]:
    """Split one turn over the budget into piece windows (LAY-004 long turn, D-05, D-18).

    With T the turn's tokens and n pieces, piece i ends after the word at which the running
    count first reaches round(i * T / n), half up, and after the zero-step words that follow
    it. n starts at ceil(T / max_tokens) and grows by one until every piece fits. Each
    utterance a piece touches renders with its `Name: ` prefix, so a piece that starts
    inside an utterance repeats it. D-18: when the prefix alone reaches the budget, there
    is one piece per word where the running count goes up; each piece holds the prefix
    and at most one token, the only window allowed over the budget.
    """
    speaker = turn[0].speaker
    prefix = token_count(f"{speaker}: ") if speaker is not None else 0
    room = max_tokens - prefix
    limit = max(1, min(room, _MAX_WORD_TOKENS))
    words: list[_Word] = []
    for position, record in enumerate(turn):
        for word in record.text.split():
            cost = token_count(word)
            if cost <= limit:
                words.append(_Word(word, cost, position, False))
                continue
            for number, part in enumerate(_token_parts(word)):
                words.append(_Word(part, token_count(part), position, number > 0))

    # Running count of the turn text: a record's first word also carries its prefix.
    steps = [
        word.cost + (prefix if j == 0 or words[j - 1].turn_record != word.turn_record else 0)
        for j, word in enumerate(words)
    ]
    running = list(accumulate(steps))
    text_running = list(accumulate(word.cost for word in words))
    total = running[-1]

    def pieces(ends: list[int]) -> list[tuple[int, int]]:
        """Word spans ending at `ends`; two ends on one word give one piece."""
        spans: list[tuple[int, int]] = []
        start = 0
        for end in ends:
            # Zero-step words (the running count does not go up) after the word that
            # reaches the target stay in this piece.
            end = bisect_right(running, running[end]) - 1
            if end >= start:
                spans.append((start, end))
                start = end + 1
        if start < len(words):
            spans[-1] = (spans[-1][0], len(words) - 1)
        return spans

    def cost(start: int, end: int) -> int:
        text = text_running[end] - (text_running[start - 1] if start else 0)
        return text + prefix * (words[end].turn_record - words[start].turn_record + 1)

    def render(spans: list[tuple[int, int]]) -> list[Window]:
        windows = []
        for start, end in spans:
            units: list[list[str]] = []
            records: list[int] = []
            for j in range(start, end + 1):
                word = words[j]
                if not records or records[-1] != word.turn_record:
                    records.append(word.turn_record)
                    units.append([word.text])
                elif word.glued:
                    units[-1][-1] += word.text
                else:
                    units[-1].append(word.text)
            text = " ".join(unit_text(speaker, " ".join(unit)) for unit in units)
            windows.append(Window(tuple(turn[position].index for position in records), text))
        return windows

    # Words where the running count goes up: a tokenless first word (`...`) still adds the
    # `Name: ` prefix, so it is a place to cut too (LAY-004).
    positive = [j for j, step in enumerate(steps) if step > 0]
    if room > 0:
        text_total = text_running[-1]
        # No smaller n can fit: n pieces hold at most n * max_tokens tokens, of which at
        # least n * prefix are prefixes.
        n = max(-(-total // max_tokens), -(-text_total // room))
        while n <= len(positive):
            targets = [(2 * i * total + n) // (2 * n) for i in range(1, n + 1)]
            spans = pieces([bisect_left(running, target) for target in targets])
            if all(cost(start, end) <= max_tokens for start, end in spans):
                windows = render(spans)
                if all(token_count(window.text) <= max_tokens for window in windows):
                    return windows
            n += 1
    # D-18 (and the last resort): one piece per word where the running count goes up;
    # each piece holds the prefix and at most one token.
    return render(pieces(positive or [len(words) - 1]))


def build_windows(
    records: Sequence[Record], *, max_tokens: int, overlap_max_tokens: int
) -> list[Window]:
    """Build windows greedily from whole turns (LAY-004).

    A turn's cost is the token count of its window text, so `Name: ` prefixes count.
    The next window starts with the closed window's last turn only when the closed window
    has two or more turns, that turn costs at most `overlap_max_tokens`, and it fits the
    budget together with the next turn. A turn over the budget is split into piece windows
    (`_split_turn`); no overlap follows them.
    """
    turns = _turns(records)
    costs = [token_count(_window([turn]).text) for turn in turns]
    windows: list[Window] = []
    current: list[int] = []
    k = 0
    while k < len(turns):
        if costs[k] > max_tokens:
            if current:
                windows.append(_window(turns[j] for j in current))
                current = []
            windows.extend(_split_turn(turns[k], max_tokens))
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


def window_header(
    title: str, date: str | None, speakers: Iterable[str | None], *, segment_title: str | None = None,
) -> str:
    """Render the meeting, optional generated segment title, and known speakers."""
    known = [speaker for speaker in speakers if speaker is not None]
    fields = [title, date or "no date"]
    if segment_title is not None:
        fields.append(segment_title)
    fields.append(", ".join(known))
    return " | ".join(fields)
