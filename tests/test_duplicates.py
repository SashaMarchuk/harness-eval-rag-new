"""Duplicate recordings and their primary (COL-004, COL-005, D-10 to D-13, ticket checks 4, 5).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
Design: openspec/changes/add-collections-and-hybrid-search/design.md, decision D4.

Meetings are synthetic: `synthetic_words` gives distinct tokens, and `replace_every` swaps
every k-th word for a token that occurs nowhere in the meeting, as the COL-004 scenarios
describe. Stores are read only inside `closing(...)` and closed before the next `main`
call: DuckDB keeps one instance per path in a process (39-RESEARCH Pitfall 1).
"""

import datetime
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb

from mnv.cli import main
from mnv.config import DuplicateSettings
from mnv.duplicates import (
    DuplicateMember,
    find_links,
    jaccard,
    normalized_text,
    text_hash,
    word_shingles,
)
from mnv.ingest import Transcript, Utterance

MEETING_NAME = "2026-11-03-design-review.txt"
SAME_SOURCE_RULES = ["{source: recorder, collection: eng}", "{source: notes, collection: eng}"]


def synthetic_words(seed: int, count: int = 600) -> list[str]:
    return [f"t{seed}w{index}" for index in range(count)]


def replace_every(words: list[str], k: int, tag: str, start: int | None = None) -> list[str]:
    """Replace the words at 1-based positions start, start + k, ... (start defaults to k)."""
    first = k if start is None else start
    copy = list(words)
    for position in range(first, len(words) + 1, k):
        copy[position - 1] = f"{tag}x{position}"
    return copy


def meeting_bytes(words: list[str], *, crlf: bool = False) -> bytes:
    """12 speaker lines of 50 words, alternating Ada and Bo, 30 seconds apart."""
    lines = []
    for number in range(len(words) // 50):
        speaker = "Ada" if number % 2 == 0 else "Bo"
        stamp = datetime.timedelta(seconds=30 * number)
        hours, rest = divmod(int(stamp.total_seconds()), 3600)
        text = " ".join(words[number * 50 : (number + 1) * 50])
        lines.append(f"[{hours:02}:{rest // 60:02}:{rest % 60:02}] {speaker}: {text}")
    newline = "\r\n" if crlf else "\n"
    return (newline.join(lines) + newline).encode("utf-8")


def write_meeting(path: Path, words: list[str], *, crlf: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(meeting_bytes(words, crlf=crlf))


def _write_config(
    tmp_path: Path,
    rules: list[str] = SAME_SOURCE_RULES,
    priority: list[str] | None = None,
) -> None:
    lines = [
        "sources:",
        "  recorder: {type: folder, path: recorder}",
        "  notes: {type: folder, path: notes}",
        "collections:",
        "  eng: {}",
        "  finance: {}",
        "routing:",
        "  rules:",
        *(f"    - {rule}" for rule in rules),
    ]
    if priority is not None:
        lines.append(f"duplicates: {{source_priority: [{', '.join(priority)}]}}")
    (tmp_path / "mnv.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _project(tmp_path: Path, monkeypatch, **config) -> None:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, **config)


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync_and_build(capsys, *build_args: str) -> list[str]:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    code, out, err = _run(capsys, "build", *build_args)
    assert (code, err) == (0, [])
    return out


def _manifest(tmp_path: Path, sql: str, params: tuple = ()) -> list[tuple]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def _meeting_id(tmp_path: Path, source: str, name: str = MEETING_NAME) -> str:
    rows = _manifest(
        tmp_path, "SELECT meeting_id FROM files WHERE source = ? AND name = ?", (source, name)
    )
    assert len(rows) == 1
    return rows[0][0]


def _store(tmp_path: Path, collection: str) -> Path:
    return tmp_path / "index" / collection / "layers.duckdb"


def _links(tmp_path: Path, collection: str) -> dict[str, str | None]:
    with closing(duckdb.connect(str(_store(tmp_path, collection)), read_only=True)) as conn:
        return dict(conn.execute("SELECT meeting_id, duplicate_of FROM meetings").fetchall())


def _pairs(tmp_path: Path) -> list[tuple]:
    return _manifest(tmp_path, "SELECT * FROM duplicate_pairs ORDER BY collection, meeting_a")


def _transcript(
    words: list[str],
    *,
    date: datetime.date | None = datetime.date(2026, 11, 3),
    last_start: int | None = 330,
) -> Transcript:
    """Two utterances; the duration is the start of the last one, unknown when it is None."""
    half = len(words) // 2
    return Transcript(
        title=None,
        utterances=[
            Utterance("Ada", None if last_start is None else 0, " ".join(words[:half])),
            Utterance("Bo", last_start, " ".join(words[half:])),
        ],
        date=date,
    )


def _member(
    meeting_id: str,
    transcript: Transcript,
    *,
    source: str = "recorder",
    first_sync: str = "2026-12-01T00:00:00+00:00",
) -> DuplicateMember:
    return DuplicateMember(meeting_id, source, first_sync, transcript)


def test_normalized_text_ignores_case_width_and_spacing():
    loud = Transcript(title=None, utterances=[Utterance("A", None, "Hello  WORLD ﬁne")])
    quiet = Transcript(title=None, utterances=[Utterance("B", 7, "hello world fine")])
    assert normalized_text(loud) == "hello world fine"
    assert text_hash(normalized_text(loud)) == text_hash(normalized_text(quiet))


def test_exact_copy_with_crlf_is_linked(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, words)
    write_meeting(tmp_path / "notes" / MEETING_NAME, words, crlf=True)
    lf = (tmp_path / "recorder" / MEETING_NAME).read_bytes()
    crlf = (tmp_path / "notes" / MEETING_NAME).read_bytes()
    # The files differ, so only the normalized text can link them (D-10).
    assert hashlib.sha256(lf).digest() != hashlib.sha256(crlf).digest()

    out = _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    links = _links(tmp_path, "eng")
    assert set(links) == {recorder, notes}
    primaries = [meeting_id for meeting_id, target in links.items() if target is None]
    assert len(primaries) == 1
    (copy,) = set(links) - set(primaries)
    assert links[copy] == primaries[0]
    assert f"{copy}: duplicate of {primaries[0]}" in out


def _shingles(words: list[str]) -> frozenset:
    return word_shingles(" ".join(words))


def _copy_in_notes(tmp_path: Path, original: list[str], copy: list[str]) -> None:
    write_meeting(tmp_path / "recorder" / MEETING_NAME, original)
    write_meeting(tmp_path / "notes" / MEETING_NAME, copy)


def test_word_shingle_jaccard_matches_design_d4():
    words = synthetic_words(1)
    tenth = jaccard(_shingles(words), _shingles(replace_every(words, 10, "r")))
    seventh = jaccard(_shingles(words), _shingles(replace_every(words, 7, "r")))
    assert 0.53 <= tenth <= 0.55
    assert 0.39 <= seventh <= 0.41


def test_second_transcription_is_linked(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 10, "notes"))

    out = _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    links = _links(tmp_path, "eng")
    # No priority is set and both share one first sync, so the smaller id is primary.
    primary, copy = sorted([recorder, notes])
    assert links == {primary: None, copy: primary}
    assert f"{copy}: duplicate of {primary}" in out
    assert _pairs(tmp_path) == []


def test_review_band_pair_is_listed_not_linked(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 7, "notes"))

    out = _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {recorder: None, notes: None}
    assert not any("duplicate of" in line for line in out)
    first, second = sorted([recorder, notes])
    ((collection, meeting_a, meeting_b, similarity),) = _pairs(tmp_path)
    assert (collection, meeting_a, meeting_b) == ("eng", first, second)
    assert 0.39 <= similarity <= 0.41
    code, out, err = _run(capsys, "review")
    assert (code, err) == (0, [])
    assert out == [f"{first}\teng\tpossible duplicate of {second}\tsimilarity 0.40"]


def test_two_meetings_on_one_day_are_not_linked(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    _copy_in_notes(tmp_path, synthetic_words(1), synthetic_words(2))

    out = _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {recorder: None, notes: None}
    assert not any("duplicate of" in line for line in out)
    assert _pairs(tmp_path) == []
    code, out, _ = _run(capsys, "review")
    assert (code, out) == (0, ["nothing to review"])


def _linked(original: Transcript, copy: Transcript) -> bool:
    links = find_links([_member("a", original), _member("b", copy)], DuplicateSettings())
    return links.duplicate_of == {"a": None, "b": "a"}


def test_jaccard_path_needs_equal_known_dates_and_close_durations():
    words = synthetic_words(1)
    tenth = replace_every(words, 10, "r")
    other_day = datetime.date(2026, 11, 4)
    assert _linked(_transcript(words), _transcript(tenth))
    # D-11: both dates known and equal.
    assert not _linked(_transcript(words), _transcript(tenth, date=other_day))
    assert not _linked(_transcript(words), _transcript(tenth, date=None))
    assert not _linked(_transcript(words, date=None), _transcript(tenth, date=None))
    # Known durations differ by at most 10 percent of the longer one.
    assert not _linked(_transcript(words, last_start=100), _transcript(tenth, last_start=115))
    assert _linked(_transcript(words, last_start=100), _transcript(tenth, last_start=109))
    # One unknown duration skips the guard.
    assert _linked(_transcript(words, last_start=100), _transcript(tenth, last_start=None))
    # The exact path has no date or duration guard.
    assert _linked(
        _transcript(words, last_start=100),
        _transcript(words, date=other_day, last_start=200),
    )
