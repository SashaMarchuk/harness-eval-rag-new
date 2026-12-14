"""LAY-004 turn windows and LAY-005 window rows and headers.

The requirement text is in openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
Expected values are written by hand; turns are built from one-token words such as `w001`.
"""

from itertools import combinations
from pathlib import Path

import duckdb
import pytest

from mnv import store
from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance
from mnv.layers import build_meeting_layers
from mnv.windows import Record, build_windows, token_count, window_header

ROOT = Path(__file__).resolve().parent.parent
WEEKLY_SYNC = ROOT / "data" / "2026-11-03-weekly-sync.txt"


def words(count: int, start: int = 1) -> str:
    """`count` one-token words, `w001 w002 ...`, numbered from `start`."""
    return " ".join(f"w{number:03}" for number in range(start, start + count))


def speakerless(*counts: int) -> list[Record]:
    """One speakerless record (so one turn) per word count, with distinct words."""
    records, start = [], 1
    for index, count in enumerate(counts):
        records.append(Record(index, None, words(count, start)))
        start += count
    return records


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello, world", 2),
        ("SPEAKER_00: hi", 3),
        ("漢字かなabc漢", 6),
        ("한국어 텍스트", 6),
        ("ｶﾀｶﾅ", 4),
        ("п'ятницю", 2),
    ],
    ids=["latin", "underscore", "mixed-script", "korean", "halfwidth-katakana", "apostrophe"],
)
def test_token_count_counts_tokens_and_cjk_characters(text, expected):
    """LAY-004 "Token count": tokenize elements; each CJK character counts as one (A1)."""
    assert token_count(text) == expected


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ((100, 50, 100), [(0, 1), (1, 2)]),
        ((100, 60, 100), [(0, 1), (1, 2)]),
        ((100, 50, 160), [(0, 1), (2,)]),
        ((50, 160), [(0,), (1,)]),
        ((100, 61, 100), [(0, 1), (2,)]),
    ],
    ids=["short-last-turn-fits", "last-turn-at-limit", "no-room-for-next", "one-turn-window", "last-turn-61"],
)
def test_overlap_rule(counts, expected):
    """LAY-004 "Overlap rule": only a short last turn of a two-turn window that fits the next."""
    windows = build_windows(speakerless(*counts), max_tokens=200, overlap_max_tokens=60)
    assert [window.records for window in windows] == expected


def test_forty_turns_respect_budget():
    """LAY-004 "Windows respect the budget", ticket check 11: 40 turns of 20 to 80 tokens."""
    # Word counts; with the one-token `Anna: ` or `Marco: ` prefix a turn costs 20 to 80.
    cycle = [19, 79, 45, 30, 59, 22, 71, 38, 64, 27]
    records = [
        Record(index, "Anna" if index % 2 == 0 else "Marco", words(cycle[index % 10]))
        for index in range(40)
    ]
    assert {token_count(f"{r.speaker}: {r.text}") for r in records} >= {20, 80}
    assert all(20 <= token_count(f"{r.speaker}: {r.text}") <= 80 for r in records)

    windows = build_windows(records, max_tokens=200, overlap_max_tokens=60)

    assert all(token_count(window.text) <= 200 for window in windows)
    assert {index for window in windows for index in window.records} == set(range(40))
    for window in windows:
        assert list(window.records) == list(range(window.records[0], window.records[-1] + 1))
    assert [window.records[0] for window in windows] == sorted(
        window.records[0] for window in windows
    )
    shared = [set(a.records) & set(b.records) for a, b in combinations(windows, 2)]
    assert all(len(turns) <= 1 for turns in shared)
    # The overlap rule fired, so the "at most one shared turn" check is not vacuous.
    assert any(shared)


def test_one_short_utterance_is_one_window():
    """LAY-004 empty edge: one short utterance gives one window and one segment."""
    records = [Record(0, None, words(5))]
    assert build_windows(records, max_tokens=200, overlap_max_tokens=60) == [
        ((0,), words(5)),
    ]
    transcript = Transcript(None, [Utterance(None, None, words(5))])
    layers = build_meeting_layers("short", transcript, get_embedder("hash"))
    assert [window.text for window in layers.windows] == [words(5)]
    assert len(layers.segments) == 1


def test_window_text_prefixes_known_speakers():
    """LAY-005 "Window text": `Anna: ` before Anna's utterance, no prefix for an unknown one."""
    records = [Record(0, "Anna", "x"), Record(1, None, "y")]
    windows = build_windows(records, max_tokens=200, overlap_max_tokens=60)
    assert [(window.records, window.text) for window in windows] == [((0, 1), "Anna: x y")]


@pytest.mark.parametrize(
    ("date", "speakers", "expected"),
    [
        ("2026-11-03", ["Anna", "Marco"], "Weekly sync — 2026-11-03 | 2026-11-03 | Anna, Marco"),
        (None, ["Anna", None, "Priya"], "Weekly sync — 2026-11-03 | no date | Anna, Priya"),
        ("2026-11-03", [None], "Weekly sync — 2026-11-03 | 2026-11-03 | "),
    ],
    ids=["date-and-speakers", "no-date", "no-known-speaker"],
)
def test_window_header_format(date, speakers, expected):
    """LAY-005 header: `<title> | <date or "no date"> | <known speakers>`."""
    assert window_header("Weekly sync — 2026-11-03", date, speakers) == expected


def test_window_header_is_stored_and_text_has_none(tmp_path):
    """LAY-005 "The header is stored, not returned"; header and text are stored unfolded."""
    store.ingest(WEEKLY_SYNC, tmp_path, "hash")
    with duckdb.connect(str(tmp_path / store.STORE_FILE), read_only=True) as connection:
        rows = connection.execute("SELECT header, text FROM windows ORDER BY window_id").fetchall()
    assert [header for header, _ in rows] == [
        "Weekly sync — 2026-11-03 | 2026-11-03 | Anna, Marco, Priya"
    ]
    text = rows[0][1]
    assert not text.startswith("Weekly sync")
    assert text.startswith("Anna: Morning everyone. Three items today:")
