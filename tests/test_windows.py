"""LAY-004 turn windows and LAY-005 window rows and headers.

The requirement text is in openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
Expected values are written by hand; turns are built from one-token words such as `w001`.
"""

from itertools import combinations
from pathlib import Path

import duckdb
import httpx
import pytest

from mnv import store
from mnv.config import RoleConfig
from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import build_meeting_layers
from mnv.windows import Record, build_windows, token_count, window_header

ROOT = Path(__file__).resolve().parent.parent
WEEKLY_SYNC = ROOT / "data" / "2026-11-03-weekly-sync.txt"
UKRAINIAN = ROOT / "tests" / "fixtures" / "formats" / "ukrainian.txt"
TOPICS = ROOT / "tests" / "fixtures" / "topics.txt"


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


def split(records, max_tokens=200):
    return build_windows(records, max_tokens=max_tokens, overlap_max_tokens=60)


@pytest.mark.parametrize(
    ("count", "expected"),
    [(200, [200]), (201, [101, 100])],
    ids=["exactly-200", "201"],
)
def test_turn_at_budget_edge(count, expected):
    """LAY-004 adjacency: a 200-token turn is one window; a 201-token turn is split in two."""
    windows = split([Record(0, None, words(count))])
    assert [token_count(window.text) for window in windows] == expected
    assert all(window.records == (0,) for window in windows)
    assert " ".join(window.text for window in windows) == words(count)


def test_long_turn_split_167_166_167():
    """LAY-004 "A long turn is split", D-05, ticket check 11: 500 one-token words."""
    transcript = Transcript(None, [Utterance(None, None, words(500))])
    layers = build_meeting_layers("long", transcript, get_embedder("hash"))
    windows = layers.windows
    assert [token_count(window.text) for window in windows] == [167, 166, 167]
    assert [window.text for window in windows] == [
        words(167), words(166, 168), words(167, 334)
    ]
    assert all(
        (window.first_utterance, window.last_utterance) == ("long#u0001", "long#u0001")
        for window in windows
    )
    assert " ".join(window.text for window in windows) == words(500)
    assert layers.utterances[0].window_ids == ["long#w0001", "long#w0002", "long#w0003"]


def test_long_speaker_turn_pieces_within_budget():
    """D-05: pieces of an Anna turn of two utterances (450 tokens) each start `Anna: `."""
    records = [
        Record(0, "Marco", words(10, 900)),
        Record(1, "Anna", words(250, 1)),
        Record(2, "Anna", words(198, 251)),
        Record(3, "Marco", words(10, 950)),
    ]
    windows = split(records)
    # n = 3 and the running count, `Anna: ` included, first reaches 150, 300 and 450
    # at w149, w298 and w448; a piece that starts inside an utterance repeats the prefix.
    assert windows == [
        ((0,), "Marco: " + words(10, 900)),
        ((1,), "Anna: " + words(149, 1)),
        ((1, 2), "Anna: " + words(101, 150) + " Anna: " + words(48, 251)),
        ((2,), "Anna: " + words(150, 299)),
        ((3,), "Marco: " + words(10, 950)),
    ]
    assert [token_count(window.text) for window in windows] == [11, 150, 151, 151, 11]


CJK_RUN = ("日本語漢字かなカナ한국" * 45)[:450]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (CJK_RUN, [CJK_RUN[:150], CJK_RUN[150:300], CJK_RUN[300:]]),
        ("a b c " + CJK_RUN[:200], ["a b c " + CJK_RUN[:99], CJK_RUN[99:200]]),
    ],
    ids=["450-character-run", "short-words-then-200-character-run"],
)
def test_long_cjk_run_is_cut_inside_the_word(text, expected):
    """D-05, T-38-09: a run with no spaces over the budget is cut between CJK characters."""
    windows = split([Record(0, None, text)])
    assert [window.text for window in windows] == expected
    assert all(token_count(window.text) <= 200 for window in windows)
    assert all(window.records == (0,) for window in windows)
    # No text is lost: the run is cut, never shortened.
    assert "".join(window.text for window in windows).replace(" ", "") == text.replace(" ", "")


@pytest.mark.parametrize(
    ("length", "expected"),
    [(16, [144, 128, 128]), (17, [142, 141, 142])],
    ids=["16-token-words-stay-whole", "17-token-words-are-cut"],
)
def test_split_cuts_only_words_over_16_tokens(length, expected):
    """D-05, T-38-09: a word of more than 16 tokens is cut into one-token parts.

    25 words of 16 CJK characters (400 tokens) do not fit as 208 + 192 and give 144, 128
    and 128 whole words; 25 words of 17 (425 tokens) are cut at 142, 283 and 425.
    """
    word = "漢" * length
    windows = split([Record(0, None, " ".join([word] * 25))])
    assert [token_count(window.text) for window in windows] == expected
    whole = all(part == word for window in windows for part in window.text.split())
    assert whole is (length == 16)


@pytest.mark.parametrize("name_tokens", [50, 60], ids=["name-at-budget", "name-over-budget"])
def test_prefix_over_budget_keeps_one_token(name_tokens):
    """D-18: a `Name: ` prefix of the budget or more gives the full prefix plus one token."""
    name = " ".join(f"n{number:02}" for number in range(name_tokens))
    text = "Hello, world. This is fine"
    windows = split([Record(0, name, text)], max_tokens=50)
    assert all(window.records == (0,) for window in windows)
    assert all(window.text.startswith(f"{name}: ") for window in windows)
    pieces = [window.text.removeprefix(f"{name}: ") for window in windows]
    assert all(token_count(piece) == 1 for piece in pieces)
    assert all(token_count(window.text) == name_tokens + 1 for window in windows)
    assert " ".join(pieces) == text


def test_prefix_over_budget_with_tokenless_utterances():
    """D-18, review WR-06: each tokenless utterance is its own piece, never merged.

    A 50-token name fills the budget alone. Before the WR-01 fix, `...`, `...` and `ok`
    shared one window of 151 tokens, more than the prefix plus one token D-18 allows.
    """
    name = " ".join(f"n{number:02}" for number in range(50))
    records = [
        Record(0, name, "hi"), Record(1, name, "..."), Record(2, name, "..."), Record(3, name, "ok"),
    ]
    windows = build_windows(records, max_tokens=50, overlap_max_tokens=10)
    assert [window.records for window in windows] == [(0,), (1,), (2,), (3,)]
    assert [token_count(window.text) for window in windows] == [51, 50, 50, 51]
    assert [window.text for window in windows] == [
        f"{name}: {record.text}" for record in records
    ]


@pytest.mark.parametrize(
    ("records", "max_tokens", "overlap"),
    [
        ([Record(i, "Anna", "...") for i in range(250)], 200, 60),
        ([Record(0, "Anna", "ok")] + [Record(i, "Anna", "...") for i in range(1, 100)], 50, 10),
    ],
    ids=["250-tokenless-utterances", "one-word-then-99-tokenless-utterances"],
)
def test_tokenless_utterances_keep_the_budget(records, max_tokens, overlap):
    """LAY-004, review WR-01: `Anna: ...` lines cost only their prefix, yet fill the budget.

    Each utterance whose text has no token still adds its `Anna: ` prefix to the running
    count, so the split must cut between such utterances instead of keeping one piece.
    """
    windows = build_windows(records, max_tokens=max_tokens, overlap_max_tokens=overlap)
    assert len(windows) > 1
    assert all(token_count(window.text) <= max_tokens for window in windows)
    # Every utterance is in exactly one piece, in order, and its text is kept.
    assert [index for window in windows for index in window.records] == list(range(len(records)))
    assert " ".join(window.text for window in windows) == " ".join(
        f"Anna: {record.text}" for record in records
    )


def test_unpunctuated_ukrainian_fixture():
    """LAY-004 "Text without punctuation", ticket check 11: the SRC-007 fixture."""
    transcript = read_transcript(UKRAINIAN)
    layers = build_meeting_layers("ukrainian", transcript, get_embedder("hash"))
    assert sum(len(u.text.split()) for u in transcript.utterances) == 300
    assert all(token_count(window.text) <= 200 for window in layers.windows)
    texts = {window.window_id: window.text.split() for window in layers.windows}
    for utterance in layers.utterances:
        for word in utterance.text.split():
            assert any(word in texts[window_id] for window_id in utterance.window_ids)


def _scripted_embedder(openai_transport, monkeypatch):
    """An openai embedder over scripted replies; the role keeps the default max_input_chars."""
    fake = openai_transport(*[
        httpx.Response(200, json={"data": [{"index": 0, "embedding": [1, 2, 3]}]})
        for _ in range(2)
    ])
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    role = RoleConfig("openai", {"base_url": "http://127.0.0.1:11434/v1", "model": "fake-embed"})
    return fake, get_embedder("openai", role=role)


def test_full_ukrainian_window_is_not_cut(openai_transport, monkeypatch):
    """LAY-004 "A full window is not cut", ticket check 11, CFG-005."""
    transcript = read_transcript(UKRAINIAN)
    fixture_words = [word for u in transcript.utterances for word in u.text.split()]
    windows = split([Record(0, None, " ".join(fixture_words[:200]))])
    assert [token_count(window.text) for window in windows] == [200]
    full = window_header(transcript.title, None, [None]) + "\n" + windows[0].text

    fake, backend = _scripted_embedder(openai_transport, monkeypatch)
    try:
        backend.embed([full])
        assert backend.cut_count == 0
    finally:
        backend.close()
    assert fake.requests[1]["body"]["input"] == [full]


def test_window_ids_stable_across_two_stores(tmp_path):
    """LAY-005 "Stable ids", ticket check 11: one meeting in two fresh stores."""
    rows = []
    for name in ("first", "second"):
        store.ingest(TOPICS, tmp_path / name, "hash")
        with duckdb.connect(str(tmp_path / name / store.STORE_FILE), read_only=True) as db:
            rows.append(db.execute(
                "SELECT window_id, first_utterance, last_utterance, text"
                " FROM windows ORDER BY window_id"
            ).fetchall())
    assert rows[0] == rows[1]
    assert [row[0] for row in rows[0]] == [f"topics#w{number:04}" for number in range(1, 25)]
