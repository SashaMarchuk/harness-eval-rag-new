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
import pytest

import mnv.build
from mnv.cli import main
from mnv.config import DuplicateSettings
from mnv.duplicates import (
    DuplicateMember,
    find_links,
    jaccard,
    meeting_duration,
    normalized_text,
    text_hash,
    word_shingles,
)
from mnv.embeddings import HashEmbedder
from mnv.ingest import Transcript, Utterance
from mnv.layers import DEFAULT_SETTINGS
from mnv.store import StoreError, create_store_schema, insert_meeting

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
    review_threshold: float | None = None,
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
    duplicates = []
    if priority is not None:
        duplicates.append(f"source_priority: [{', '.join(priority)}]")
    if review_threshold is not None:
        duplicates.append(f"review_threshold: {review_threshold}")
    if duplicates:
        lines.append(f"duplicates: {{{', '.join(duplicates)}}}")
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


def _content(tmp_path: Path, collection: str, meeting_id: str) -> dict[str, list[tuple]]:
    """Every stored row of one meeting, embeddings included, except `duplicate_of`."""
    with closing(duckdb.connect(str(_store(tmp_path, collection)), read_only=True)) as conn:
        columns = [
            row[0]
            for row in conn.execute(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'meetings' ORDER BY ordinal_position"
            ).fetchall()
            if row[0] != "duplicate_of"
        ]
        rows = {
            "meetings": conn.execute(
                f"SELECT {', '.join(columns)} FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchall()
        }
        for table, key in (
            ("segments", "segment_id"),
            ("windows", "window_id"),
            ("utterances", "utterance_id"),
            ("term_docs", "item_type, item_id"),
        ):
            rows[table] = conn.execute(
                f"SELECT * FROM {table} WHERE meeting_id = ? ORDER BY {key}", [meeting_id]
            ).fetchall()
        rows["terms"] = conn.execute(
            "SELECT * FROM terms WHERE (item_type, item_id) IN"
            " (SELECT item_type, item_id FROM term_docs WHERE meeting_id = ?)"
            " ORDER BY item_type, item_id, term",
            [meeting_id],
        ).fetchall()
    assert all(rows.values())
    return rows


def _exact_copies(tmp_path: Path) -> None:
    words = synthetic_words(1)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, words)
    write_meeting(tmp_path / "notes" / MEETING_NAME, words, crlf=True)


def test_source_priority_chooses_primary(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch, priority=["notes", "recorder"])
    _exact_copies(tmp_path)

    _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    before = {meeting_id: _content(tmp_path, "eng", meeting_id) for meeting_id in (recorder, notes)}

    # First syncs and ids stay the same, so only the priority can flip the primary.
    _write_config(tmp_path, priority=["recorder", "notes"])
    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert _links(tmp_path, "eng") == {recorder: None, notes: recorder}
    assert f"{recorder}: unchanged" in out
    assert f"{recorder}: not a duplicate" in out
    assert f"{notes}: unchanged" in out
    assert f"{notes}: duplicate of {recorder}" in out
    assert {meeting_id: _content(tmp_path, "eng", meeting_id) for meeting_id in before} == before


def test_unlisted_sources_then_first_sync_then_id_break_ties():
    transcript = _transcript(synthetic_words(1))
    early, late = "2026-12-01T00:00:00+00:00", "2026-12-02T00:00:00+00:00"
    listed = DuplicateSettings(source_priority=("notes",))

    # A listed source beats an unlisted one that was synced earlier.
    links = find_links(
        [
            _member("a", transcript, source="other", first_sync=early),
            _member("b", transcript, source="notes", first_sync=late),
        ],
        listed,
    )
    assert links.duplicate_of == {"a": "b", "b": None}
    # Between two unlisted sources the earlier first sync wins.
    links = find_links(
        [
            _member("a", transcript, source="other", first_sync=late),
            _member("b", transcript, source="recorder", first_sync=early),
        ],
        listed,
    )
    assert links.duplicate_of == {"a": "b", "b": None}
    # With equal first syncs the smaller meeting id wins.
    links = find_links(
        [
            _member("b", transcript, source="other", first_sync=early),
            _member("a", transcript, source="recorder", first_sync=early),
        ],
        listed,
    )
    assert links.duplicate_of == {"a": None, "b": "a"}


def test_removed_primary_promotes_next_without_touching_content(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch, priority=["notes", "recorder"])
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    before = _content(tmp_path, "eng", recorder)

    (tmp_path / "notes" / MEETING_NAME).unlink()
    out = _sync_and_build(capsys)

    assert _links(tmp_path, "eng") == {recorder: None}
    assert f"{notes}: removed" in out
    assert f"{recorder}: unchanged" in out
    assert f"{recorder}: not a duplicate" in out
    assert _content(tmp_path, "eng", recorder) == before


def test_copies_in_two_collections_are_never_linked(tmp_path, monkeypatch, capsys):
    rules = ["{source: recorder, collection: eng}", "{source: notes, collection: finance}"]
    _project(tmp_path, monkeypatch, rules=rules)
    _exact_copies(tmp_path)

    out = _sync_and_build(capsys)

    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {recorder: None}
    assert _links(tmp_path, "finance") == {notes: None}
    assert not any("duplicate" in line for line in out)
    assert _pairs(tmp_path) == []


def test_removal_only_rewrite_promotes_the_next_primary(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch, priority=["notes", "recorder"])
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    before = _content(tmp_path, "eng", recorder)

    rules = ["{source: notes, collection: finance}", *SAME_SOURCE_RULES]
    _write_config(tmp_path, rules=rules, priority=["notes", "recorder"])
    code, out, err = _run(capsys, "build", "--collection", "finance")

    assert (code, err) == (0, [])
    assert _links(tmp_path, "finance") == {notes: None}
    # Resolution 1: eng only loses the notes meeting, and no meeting points at it.
    assert _links(tmp_path, "eng") == {recorder: None}
    assert f"{notes}: removed" in out
    assert f"{recorder}: not a duplicate" in out
    assert _content(tmp_path, "eng", recorder) == before


def test_links_are_transitive_and_pairs_inside_a_group_are_not_listed(
    tmp_path, monkeypatch, capsys
):
    _project(tmp_path, monkeypatch)
    a = synthetic_words(1)
    b = replace_every(a, 10, "b")
    c = replace_every(b, 20, "c", start=5)
    similarity = {
        "ab": jaccard(_shingles(a), _shingles(b)),
        "bc": jaccard(_shingles(b), _shingles(c)),
        "ac": jaccard(_shingles(a), _shingles(c)),
    }
    assert similarity["ab"] >= 0.5 and similarity["bc"] >= 0.5
    # A and C alone would only be a review-band pair.
    assert 0.3 <= similarity["ac"] < 0.5
    names = {"2026-11-03-a.txt": a, "2026-11-03-b.txt": b, "2026-11-03-c.txt": c}
    for name, words in names.items():
        write_meeting(tmp_path / "recorder" / name, words)
    (tmp_path / "notes").mkdir()

    _sync_and_build(capsys)

    ids = sorted(_meeting_id(tmp_path, "recorder", name) for name in names)
    primary = ids[0]
    assert _links(tmp_path, "eng") == {ids[0]: None, ids[1]: primary, ids[2]: primary}
    assert _pairs(tmp_path) == []
    code, out, _ = _run(capsys, "review")
    assert (code, out) == (0, ["nothing to review"])


def _file_state(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


def test_review_pairs_are_replaced_when_the_store_is_not_written(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 7, "notes"))
    _sync_and_build(capsys)
    assert len(_pairs(tmp_path)) == 1
    before = _file_state(_store(tmp_path, "eng"))

    # About 0.40 is now below the review band, so the pair goes and nothing else changes.
    _write_config(tmp_path, review_threshold=0.45)
    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert _file_state(_store(tmp_path, "eng")) == before
    assert not any(line.startswith("saved:") for line in out)
    assert _pairs(tmp_path) == []
    code, out, _ = _run(capsys, "review")
    assert (code, out) == (0, ["nothing to review"])


def test_review_pairs_of_a_removed_collection_are_dropped(tmp_path, monkeypatch, capsys):
    """COL-006 and D-12 (WR-04): when a collection leaves the configuration, its folder is
    ignored with a warning and its review-band pairs leave `mnv review` on the next build."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 7, "notes"))
    _sync_and_build(capsys)
    assert [row[0] for row in _pairs(tmp_path)] == ["eng"]
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n"
        "  recorder: {type: folder, path: recorder}\n"
        "  notes: {type: folder, path: notes}\n"
        "collections:\n"
        "  finance: {}\n",
        encoding="utf-8",
    )

    code, _, err = _run(capsys, "build")

    assert (code, err) == (0, ["mnv: warning: index/eng is not a configured collection; ignored"])
    assert _pairs(tmp_path) == []
    code, out, err = _run(capsys, "review")
    assert (code, err) == (0, [])
    assert [line.split("\t")[0] for line in out] == sorted([recorder, notes])
    assert not any("possible duplicate" in line for line in out)


def test_unchanged_linked_group_is_not_rewritten(tmp_path, monkeypatch, capsys):
    _project(tmp_path, monkeypatch)
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    links = _links(tmp_path, "eng")
    assert sorted(target is None for target in links.values()) == [False, True]
    before = _file_state(_store(tmp_path, "eng"))

    code, out, err = _run(capsys, "build")

    # D-16: a stored link that still holds is no change.
    assert (code, err) == (0, [])
    assert _file_state(_store(tmp_path, "eng")) == before
    unchanged = [f"{meeting_id}: unchanged" for meeting_id in sorted(links)]
    assert out == [*unchanged, "finance: no meetings"]
    assert _links(tmp_path, "eng") == links


def _break_cache(tmp_path: Path, meeting_id: str) -> None:
    """Make the cache copy of one meeting unreadable (invalid UTF-8), as T-39-16 does."""
    ((cache_path,),) = _manifest(
        tmp_path, "SELECT cache_path FROM files WHERE meeting_id = ?", (meeting_id,)
    )
    (tmp_path / ".mnv" / cache_path).write_bytes(b"\xc3\x28")


@pytest.mark.parametrize(
    "build_args", [(), ("--collection", "finance")], ids=["full_build", "finance_only"]
)
@pytest.mark.parametrize("leaves", ["removed", "excluded", "moved"])
def test_unreadable_copy_is_promoted_when_its_primary_leaves(
    tmp_path, monkeypatch, capsys, leaves, build_args
):
    """COL-005 (ticket #104, case 1): an unreadable copy keeps its rows, so it takes part in
    duplicate detection with what the store keeps and is promoted when its primary leaves."""
    _project(tmp_path, monkeypatch, priority=["notes", "recorder"])
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    before = _content(tmp_path, "eng", recorder)
    if leaves == "removed":
        (tmp_path / "notes" / MEETING_NAME).unlink()
        assert _run(capsys, "sync")[0] == 0
    elif leaves == "excluded":
        assert _run(capsys, "review", notes, "--exclude")[0] == 0
    else:
        assert _run(capsys, "review", notes, "--collection", "finance")[0] == 0
    _break_cache(tmp_path, recorder)

    code, out, err = _run(capsys, "build", *build_args)

    # No meeting points at the meeting that left (AC3).
    assert _links(tmp_path, "eng") == {recorder: None}
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {recorder}")
    assert f"{notes}: removed" in out
    assert f"{recorder}: not a duplicate" in out
    assert _content(tmp_path, "eng", recorder) == before

    # The same build again changes nothing.
    state = _file_state(_store(tmp_path, "eng"))
    code, out, err = _run(capsys, "build", *build_args)

    assert code == 1
    assert err == [line]
    assert not any("not a duplicate" in text or "duplicate of" in text for text in out)
    assert _file_state(_store(tmp_path, "eng")) == state
    assert _links(tmp_path, "eng") == {recorder: None}


def test_unreadable_primary_keeps_its_group(tmp_path, monkeypatch, capsys):
    """COL-005 (ticket #104, case 1b): an unreadable primary still takes part in duplicate
    detection, so its copy is not promoted and the store is not rewritten."""
    _project(tmp_path, monkeypatch, priority=["notes", "recorder"])
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    before = _file_state(_store(tmp_path, "eng"))
    _break_cache(tmp_path, notes)

    code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == {notes: None, recorder: notes}
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {notes}")
    assert not any("not a duplicate" in text for text in out)
    assert _file_state(_store(tmp_path, "eng")) == before


def _stage_unapplied_copy(tmp_path: Path, monkeypatch, capsys) -> tuple[str, str, str]:
    """Three unrelated meetings in eng; then `a` gets the text of `b` and `c` is excluded.

    The new text of `a` is synced but not built, so the store still keeps its old text.
    """
    _project(tmp_path, monkeypatch)
    names = ["2026-11-03-a.txt", "2026-11-03-b.txt", "2026-11-03-c.txt"]
    for seed, name in enumerate(names, 1):
        write_meeting(tmp_path / "recorder" / name, synthetic_words(seed))
    (tmp_path / "notes").mkdir()
    _sync_and_build(capsys)
    a, b, c = (_meeting_id(tmp_path, "recorder", name) for name in names)
    assert _links(tmp_path, "eng") == {a: None, b: None, c: None}

    write_meeting(tmp_path / "recorder" / names[0], synthetic_words(2))
    assert _run(capsys, "sync")[0] == 0
    assert _run(capsys, "review", c, "--exclude")[0] == 0
    return a, b, c


def _linked_once_applied(tmp_path: Path, capsys, a: str, b: str) -> None:
    """Once the new text of `a` is built, `a` and `b` form one group (research Pitfall 6)."""
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    links = _links(tmp_path, "eng")
    assert set(links) == {a, b}
    (primary,) = [meeting_id for meeting_id, target in links.items() if target is None]
    (copy,) = {a, b} - {primary}
    assert links[copy] == primary


def test_removal_only_links_use_stored_content(tmp_path, monkeypatch, capsys):
    """COL-006 (ticket #104, case 2): a removal-only plan applies no new content, so its
    links come from the text the store keeps, not from the newer cache copy."""
    a, b, c = _stage_unapplied_copy(tmp_path, monkeypatch, capsys)
    before = _content(tmp_path, "eng", a)

    code, out, err = _run(capsys, "build", "--collection", "finance")

    assert _links(tmp_path, "eng") == {a: None, b: None}
    assert (code, err) == (0, [])
    assert f"{c}: removed" in out
    assert not any("duplicate of" in line for line in out)
    assert _content(tmp_path, "eng", a) == before
    assert [row for row in _pairs(tmp_path) if row[0] == "eng"] == []

    _linked_once_applied(tmp_path, capsys, a, b)


def test_failed_write_links_use_stored_content(tmp_path, monkeypatch, capsys):
    """COL-006 (ticket #104, case 2): after a failed write the removal-only fallback links
    the text the store keeps; the failed insert of the new text never landed."""
    a, b, c = _stage_unapplied_copy(tmp_path, monkeypatch, capsys)
    before = _content(tmp_path, "eng", a)
    real_insert = mnv.build.insert_meeting

    def failing_insert(*args, **kwargs):
        if args[1] == a:
            raise StoreError("injected failure")
        return real_insert(*args, **kwargs)

    # Not `monkeypatch.undo()`: it would also undo `chdir` and `MNV_EMBEDDER=hash`.
    with monkeypatch.context() as patch:
        patch.setattr(mnv.build, "insert_meeting", failing_insert)
        code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == {a: None, b: None}
    assert code == 1
    assert err == ["mnv: error: injected failure. Check the meeting and configuration."]
    assert f"{c}: removed" in out
    assert not any("duplicate of" in line for line in out)
    assert _content(tmp_path, "eng", a) == before

    _linked_once_applied(tmp_path, capsys, a, b)


def _drop_utterances(tmp_path: Path, collection: str, meeting_id: str) -> None:
    """Damage a store: the meeting row stays, its utterance rows go."""
    with closing(duckdb.connect(str(_store(tmp_path, collection)))) as conn:
        conn.execute("DELETE FROM utterances WHERE meeting_id = ?", [meeting_id])


def _utterance_count(tmp_path: Path, collection: str, meeting_id: str) -> int:
    with closing(duckdb.connect(str(_store(tmp_path, collection)), read_only=True)) as conn:
        (count,) = conn.execute(
            "SELECT count(*) FROM utterances WHERE meeting_id = ?", [meeting_id]
        ).fetchone()
    return count


def test_new_content_repairs_a_meeting_without_utterances(tmp_path, monkeypatch, capsys):
    """Review WR-01 (iteration 2): the stored text of a meeting the build rewrites is only
    the failed-write fallback, so damage to it does not stop the build that repairs it."""
    _project(tmp_path, monkeypatch)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, synthetic_words(1))
    write_meeting(tmp_path / "notes" / "2026-11-05-other.txt", synthetic_words(2))
    _sync_and_build(capsys)
    recorder = _meeting_id(tmp_path, "recorder")
    _drop_utterances(tmp_path, "eng", recorder)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, synthetic_words(7))
    assert _run(capsys, "sync")[0] == 0

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert "saved: index/eng/layers.duckdb" in out
    assert _utterance_count(tmp_path, "eng", recorder) == 12


def test_damaged_fallback_text_fails_only_its_collection(tmp_path, monkeypatch, capsys):
    """Review WR-01 (iteration 2): the fallback reads the stored text only after a failed
    write. Damage to that text fails this collection's removals; the next one still builds."""
    rules = ["{source: recorder, collection: eng}", "{source: notes, collection: finance}"]
    _project(tmp_path, monkeypatch, rules=rules)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, synthetic_words(1))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(2))
    (tmp_path / "notes").mkdir()
    _sync_and_build(capsys)
    recorder = _meeting_id(tmp_path, "recorder")
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    _drop_utterances(tmp_path, "eng", recorder)
    before = _file_state(_store(tmp_path, "eng"))
    write_meeting(tmp_path / "recorder" / MEETING_NAME, synthetic_words(7))
    write_meeting(tmp_path / "notes" / "2026-11-06-budget.txt", synthetic_words(3))
    assert _run(capsys, "sync")[0] == 0
    assert _run(capsys, "review", other, "--exclude")[0] == 0
    budget = _meeting_id(tmp_path, "notes", "2026-11-06-budget.txt")
    real_insert = mnv.build.insert_meeting

    def failing_insert(*args, **kwargs):
        if args[1] == recorder:
            raise StoreError("injected failure")
        return real_insert(*args, **kwargs)

    # Not `monkeypatch.undo()`: it would also undo `chdir` and `MNV_EMBEDDER=hash`.
    with monkeypatch.context() as patch:
        patch.setattr(mnv.build, "insert_meeting", failing_insert)
        code, out, err = _run(capsys, "build")

    store = "index/eng/layers.duckdb"
    damage = f"cannot read layer store {store}: {recorder} has no utterances"
    assert code == 1
    assert err == [
        "mnv: error: injected failure. Check the meeting and configuration.",
        f"mnv: error: cannot remove meetings from {store}: {damage}. Check the meeting and configuration.",
    ]
    assert _file_state(_store(tmp_path, "eng")) == before
    assert _links(tmp_path, "finance") == {budget: None}
    assert "saved: index/finance/layers.duckdb" in out


# The reader finds no date in this name, but the meeting id `2026-11-03-sync` has one, and
# the store's `meetings.date` falls back to it (layers.py, SRC-008).
UNDATED_NAME = "2026_11_03 sync.txt"


def _stored_dates(tmp_path: Path, collection: str) -> dict[str, str | None]:
    with closing(duckdb.connect(str(_store(tmp_path, collection)), read_only=True)) as conn:
        return dict(conn.execute("SELECT meeting_id, date FROM meetings").fetchall())


def _undated_near_copies(tmp_path: Path, monkeypatch, capsys) -> tuple[str, str]:
    """Two near-copies whose reader found no date: never linked while readable (D-11)."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    write_meeting(tmp_path / "recorder" / UNDATED_NAME, words)
    write_meeting(tmp_path / "notes" / UNDATED_NAME, replace_every(words, 40, "n"))
    _sync_and_build(capsys)
    recorder = _meeting_id(tmp_path, "recorder", UNDATED_NAME)
    notes = _meeting_id(tmp_path, "notes", UNDATED_NAME)
    assert _links(tmp_path, "eng") == {recorder: None, notes: None}
    assert _stored_dates(tmp_path, "eng") == {recorder: "2026-11-03", notes: "2026-11-03"}
    assert _manifest(tmp_path, "SELECT date FROM routing") == [(None,), (None,)]
    return recorder, notes


def test_unreadable_meetings_use_the_date_their_reader_found(tmp_path, monkeypatch, capsys):
    """COL-005 (review WR-01): an unreadable meeting takes part in detection with the date
    its reader last found, not the store's id-prefix date, so no new link appears."""
    recorder, notes = _undated_near_copies(tmp_path, monkeypatch, capsys)
    before = _file_state(_store(tmp_path, "eng"))
    _break_cache(tmp_path, recorder)
    _break_cache(tmp_path, notes)

    code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == {recorder: None, notes: None}
    assert code == 1
    assert sorted(line.split(":")[2] for line in err) == sorted(
        [f" cannot read {recorder}", f" cannot read {notes}"]
    )
    assert not any("duplicate of" in line for line in out)
    assert _file_state(_store(tmp_path, "eng")) == before
    assert _pairs(tmp_path) == []


def test_unapplied_content_uses_the_date_of_its_stored_content(tmp_path, monkeypatch, capsys):
    """COL-006 (review WR-01, plan 39.1-02): a removal-only plan reads an unreadable meeting
    and a meeting with new, unapplied content from the store. Each gets the date of its
    stored content; the store's id-prefix fallback is not a date its reader found."""
    recorder, notes = _undated_near_copies(tmp_path, monkeypatch, capsys)
    other = "2026-11-05-other.txt"
    write_meeting(tmp_path / "recorder" / other, synthetic_words(3))
    _sync_and_build(capsys)
    excluded = _meeting_id(tmp_path, "recorder", other)
    before = _content(tmp_path, "eng", notes)
    write_meeting(tmp_path / "notes" / UNDATED_NAME, synthetic_words(4))
    assert _run(capsys, "sync")[0] == 0
    assert _run(capsys, "review", excluded, "--exclude")[0] == 0
    _break_cache(tmp_path, recorder)

    code, out, err = _run(capsys, "build", "--collection", "finance")

    assert _links(tmp_path, "eng") == {recorder: None, notes: None}
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {recorder}")
    assert f"{excluded}: removed" in out
    assert not any("duplicate of" in line for line in out)
    assert _content(tmp_path, "eng", notes) == before
    assert _pairs(tmp_path) == []


def test_unapplied_near_copy_keeps_its_link(tmp_path, monkeypatch, capsys):
    """COL-006 (review WR-02, iteration 2; plan 39.1-02): a removal-only plan reads a
    near-copy with new, unapplied content from the store and gives it the date of its stored
    content. The Jaccard path needs that date, so without it the link would be cleared."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 10, "notes"))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(3))
    _sync_and_build(capsys)
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    before = _links(tmp_path, "eng")
    assert sorted(target is None for target in before.values()) == [False, True, True]
    # New near-copy content for notes; the same dated name, so the same date.
    write_meeting(tmp_path / "notes" / MEETING_NAME, replace_every(words, 10, "edit"))
    assert _run(capsys, "sync")[0] == 0
    assert _run(capsys, "review", other, "--exclude")[0] == 0

    code, out, err = _run(capsys, "build", "--collection", "finance")

    assert (code, err) == (0, [])
    assert _links(tmp_path, "eng") == {k: v for k, v in before.items() if k != other}
    assert f"{other}: removed" in out
    assert not any("duplicate" in line for line in out)


def _write_dated(path: Path, day: str, words: list[str]) -> None:
    """A meeting with the header line `Design review <day>`: its reader takes that date."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(f"Design review {day}\n".encode() + meeting_bytes(words))


@pytest.mark.parametrize("variant", ["removal_only", "failed_write"])
def test_unapplied_header_date_keeps_the_stored_link(tmp_path, monkeypatch, capsys, variant):
    """COL-006 (ticket #104, verify gap): a plan that does not apply new content links the
    date the store keeps. A new header date that no build applied changes no link."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _write_dated(tmp_path / "recorder" / MEETING_NAME, "2026-11-03", words)
    _write_dated(tmp_path / "notes" / MEETING_NAME, "2026-11-03", replace_every(words, 10, "n"))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(3))
    _sync_and_build(capsys)
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    notes = _meeting_id(tmp_path, "notes")
    before = _links(tmp_path, "eng")
    assert sorted(target is None for target in before.values()) == [False, True, True]
    stored = _content(tmp_path, "eng", notes)
    # Only the header date of notes changes; the body stays the same.
    _write_dated(tmp_path / "notes" / MEETING_NAME, "2026-11-04", replace_every(words, 10, "n"))
    assert _run(capsys, "sync")[0] == 0
    assert _run(capsys, "review", other, "--exclude")[0] == 0

    if variant == "removal_only":
        code, out, err = _run(capsys, "build", "--collection", "finance")
        assert (code, err) == (0, [])
    else:
        real_insert = mnv.build.insert_meeting

        def failing_insert(*args, **kwargs):
            if args[1] == notes:
                raise StoreError("injected failure")
            return real_insert(*args, **kwargs)

        # Not `monkeypatch.undo()`: it would also undo `chdir` and `MNV_EMBEDDER=hash`.
        with monkeypatch.context() as patch:
            patch.setattr(mnv.build, "insert_meeting", failing_insert)
            code, out, err = _run(capsys, "build")
        assert (code, err) == (1, ["mnv: error: injected failure. Check the meeting and configuration."])

    assert _links(tmp_path, "eng") == {k: v for k, v in before.items() if k != other}
    assert f"{other}: removed" in out
    assert not any("duplicate" in line for line in out)
    assert _content(tmp_path, "eng", notes) == stored


@pytest.mark.parametrize("variant", ["removal_only", "full"])
def test_renamed_unchanged_file_keeps_the_stored_link(tmp_path, monkeypatch, capsys, variant):
    """COL-005, COL-006 (ticket #104, verify gap P4): a meeting whose bytes did not change is
    not rewritten, so detection uses the date the store keeps. A Drive rename with the same
    bytes changes only the manifest name (test_drive_rename_keeps_row_and_meeting_id); the
    new date in that name changes no link."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    # Both copies are dated only by their file name.
    write_meeting(tmp_path / "recorder" / MEETING_NAME, words)
    write_meeting(tmp_path / "notes" / MEETING_NAME, replace_every(words, 10, "n"))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(3))
    _sync_and_build(capsys)
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    notes = _meeting_id(tmp_path, "notes")
    before = _links(tmp_path, "eng")
    assert sorted(target is None for target in before.values()) == [False, True, True]
    stored = _content(tmp_path, "eng", notes)
    # The update `mnv sync` makes on a Drive rename with unchanged bytes.
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        with conn:
            conn.execute(
                "UPDATE files SET name = ? WHERE meeting_id = ?",
                ("2026-11-04-design-review.txt", notes),
            )
    finally:
        conn.close()

    if variant == "removal_only":
        assert _run(capsys, "review", other, "--exclude")[0] == 0
        code, out, err = _run(capsys, "build", "--collection", "finance")
        assert f"{other}: removed" in out
        before.pop(other)
    else:
        code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert _links(tmp_path, "eng") == before
    assert not any("duplicate" in line for line in out)
    assert _content(tmp_path, "eng", notes) == stored


@pytest.mark.parametrize(
    ("reader_day", "source_file", "name", "cache_path", "created_time", "expected"),
    [
        # A reader date that differs from the id prefix is the stored date as it is.
        (datetime.date(2026, 11, 4), "x.txt", "x.txt", "c/1.txt", None, datetime.date(2026, 11, 4)),
        # The stored date equals the id prefix: kept only when SRC-008 finds a date again.
        (None, "2026-11-03 x.txt", "2026-11-03 x.txt", "c/1.txt", None, datetime.date(2026, 11, 3)),
        (None, "2026_11_03 x.txt", "2026_11_03 x.txt", "c/1.txt", None, None),
        # A Google Doc export has no name date, also after a title rename.
        (None, "2026-11-03 x", "2026-11-03 x", "c/1.txt", None, None),
        (None, "2026-11-03 x", "2026-11-04 x.docx", "c/1.txt", None, None),
        (None, "x.txt", "x.txt", "c/1.txt", "2026-11-03T10:00:00+00:00", datetime.date(2026, 11, 3)),
        # A rename with a new suffix and the same bytes changes the name and the cache
        # suffix, not the stored name, which still dates the stored content.
        (None, "2026-11-03 x.txt", "x.md", "c/1.md", None, datetime.date(2026, 11, 3)),
        (None, "2026-11-03 x.srt", "x.txt", "c/1.txt", None, datetime.date(2026, 11, 3)),
    ],
    ids=[
        "reader",
        "name",
        "undated-name",
        "doc-export",
        "doc-renamed",
        "drive",
        "renamed-suffix",
        "renamed-to-txt",
    ],
)
def test_stored_date_is_the_date_of_the_stored_content(
    tmp_path, reader_day, source_file, name, cache_path, created_time, expected
):
    """SRC-008, D-11 (plan 39.1-02): the detection date of a meeting read from the store."""
    meeting_id = "2026-11-03-x"
    path = tmp_path / "layers.duckdb"
    with closing(duckdb.connect(str(path))) as conn:
        create_store_schema(conn, HashEmbedder(), None)
        insert_meeting(
            conn,
            meeting_id,
            _transcript(synthetic_words(1), date=reader_day),
            source_file=source_file,
            digest="x",
            embedder=HashEmbedder(),
            settings=DEFAULT_SETTINGS,
        )
    rows = {meeting_id: mnv.build._FileRow("recorder", "2026-12-01", cache_path, created_time, name)}

    assert mnv.build._stored_dates(path, {meeting_id}, rows) == {meeting_id: expected}


def test_stored_transcript_round_trips_detection_input(tmp_path):
    """D-10 (review WR-02): the text and duration rebuilt from stored rows equal those of the
    original transcript, also when the store keeps utterances in time order."""
    cases = {
        "2026-11-03-out-of-order": [Utterance("A", 50, "c d"), Utterance("B", 10, "a b")],
        "2026-11-03-mixed": [
            Utterance("A", 50, "x"),
            Utterance("B", None, "y"),
            Utterance("A", 10, "z"),
        ],
        "2026-11-03-blanks": [
            Utterance("A", 5, "  "),
            Utterance("B", 7, "Hello  WORLD \ufb01ne"),
            Utterance("A", 3, "\u00a0"),
        ],
        "2026-11-03-untimed": [Utterance("A", None, "late"), Utterance("B", None, "early")],
    }
    path = tmp_path / "layers.duckdb"
    with closing(duckdb.connect(str(path))) as conn:
        create_store_schema(conn, HashEmbedder(), None)
        for meeting_id, utterances in cases.items():
            insert_meeting(
                conn,
                meeting_id,
                Transcript(title=None, utterances=utterances),
                source_file=meeting_id,
                digest="x",
                embedder=HashEmbedder(),
                settings=DEFAULT_SETTINGS,
            )

    got = mnv.build._stored_transcripts(path, set(cases))

    assert set(got) == set(cases)
    for meeting_id, utterances in cases.items():
        original = Transcript(title=None, utterances=utterances)
        assert normalized_text(got[meeting_id]) == normalized_text(original)
        assert meeting_duration(got[meeting_id]) == meeting_duration(original)


def test_unreadable_exact_copy_stays_linked_by_its_stored_text(tmp_path, monkeypatch, capsys):
    """D-10 (review WR-02): copies with different dates link only by their text hash, so an
    unreadable copy stays linked only when the store gives back its exact text."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    write_meeting(tmp_path / "recorder" / MEETING_NAME, words)
    write_meeting(tmp_path / "notes" / "2026-11-04-design-review.txt", words)
    _sync_and_build(capsys)
    recorder = _meeting_id(tmp_path, "recorder")
    notes = _meeting_id(tmp_path, "notes", "2026-11-04-design-review.txt")
    links = _links(tmp_path, "eng")
    (copy,) = [meeting_id for meeting_id, target in links.items() if target is not None]
    assert set(links) == {recorder, notes}
    before = _file_state(_store(tmp_path, "eng"))
    _break_cache(tmp_path, copy)

    code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == links
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {copy}")
    assert not any("not a duplicate" in text for text in out)
    assert _file_state(_store(tmp_path, "eng")) == before


def test_unreadable_near_copy_stays_linked_by_its_date(tmp_path, monkeypatch, capsys):
    """D-11 (review WR-02): a near-copy links only on the Jaccard path, which needs a known
    date, so an unreadable near-copy stays linked only when its date is kept."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    _copy_in_notes(tmp_path, words, replace_every(words, 10, "notes"))
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    primary, copy = sorted([recorder, notes])
    assert _links(tmp_path, "eng") == {primary: None, copy: primary}
    before = _file_state(_store(tmp_path, "eng"))
    _break_cache(tmp_path, copy)

    code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == {primary: None, copy: primary}
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {copy}")
    assert not any("not a duplicate" in text for text in out)
    assert _file_state(_store(tmp_path, "eng")) == before
    assert _pairs(tmp_path) == []


def _malformed_created_time(tmp_path: Path, meeting_id: str) -> None:
    """A malformed Drive created time: the reader fails, so the file is unreadable too."""
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    with closing(conn), conn:
        conn.execute(
            "UPDATE files SET created_time = 'not a date' WHERE meeting_id = ?", (meeting_id,)
        )


def test_malformed_created_time_is_a_command_error(tmp_path, monkeypatch, capsys):
    """Review IN-01 (plan 39.1-02): a malformed manifest value that the stored date needs
    stops the build with an `mnv: error:` line, not a traceback, and no store changes.
    The stored date equals the id prefix and the stored header and name hold no date, so
    only the Drive created time can tell whether the reader found one."""
    recorder, _ = _undated_near_copies(tmp_path, monkeypatch, capsys)
    before = _file_state(_store(tmp_path, "eng"))
    _malformed_created_time(tmp_path, recorder)

    code, out, err = _run(capsys, "build")

    assert code == 1
    assert err == [f"mnv: error: manifest has an invalid created time for {recorder}: 'not a date'. Check the meeting and configuration."]
    assert out == []
    assert _file_state(_store(tmp_path, "eng")) == before


def test_malformed_created_time_of_an_excluded_meeting_is_not_read(
    tmp_path, monkeypatch, capsys
):
    """Review IN-01 (iteration 2, plan 39.1-02): only a meeting whose stored date detection
    reads has its manifest created time parsed, so excluding it still removes it."""
    recorder, notes = _undated_near_copies(tmp_path, monkeypatch, capsys)
    _malformed_created_time(tmp_path, recorder)
    assert _run(capsys, "review", recorder, "--exclude")[0] == 0

    code, out, err = _run(capsys, "build")

    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {recorder}")
    assert _links(tmp_path, "eng") == {notes: None}
    assert f"{recorder}: removed" in out


def test_stored_meeting_without_utterances_is_a_store_error(tmp_path):
    """Review IN-03: a damaged store with a meeting but no utterance rows is an error, not an
    empty text that the exact path would link with every other empty one (D-10)."""
    path = tmp_path / "layers.duckdb"
    with closing(duckdb.connect(str(path))) as conn:
        create_store_schema(conn, HashEmbedder(), None)
        for meeting_id in ("2026-11-03-a", "2026-11-03-b"):
            insert_meeting(
                conn,
                meeting_id,
                Transcript(title=None, utterances=[Utterance("A", 0, meeting_id)]),
                source_file=meeting_id,
                digest="x",
                embedder=HashEmbedder(),
                settings=DEFAULT_SETTINGS,
            )
        conn.execute("DELETE FROM utterances WHERE meeting_id = '2026-11-03-b'")

    assert set(mnv.build._stored_transcripts(path, {"2026-11-03-a"})) == {"2026-11-03-a"}
    with pytest.raises(StoreError) as caught:
        mnv.build._stored_transcripts(path, {"2026-11-03-a", "2026-11-03-b"})
    assert str(caught.value) == (
        f"cannot read layer store {path.as_posix()}: 2026-11-03-b has no utterances"
    )


def test_unreadable_copy_is_never_linked_across_collections(tmp_path, monkeypatch, capsys):
    """COL-005 (review IN-04): an unreadable copy is read from its own collection's store only,
    so it never links with an exact copy in another collection."""
    rules = ["{source: recorder, collection: eng}", "{source: notes, collection: finance}"]
    _project(tmp_path, monkeypatch, rules=rules)
    _exact_copies(tmp_path)
    _sync_and_build(capsys)
    recorder, notes = _meeting_id(tmp_path, "recorder"), _meeting_id(tmp_path, "notes")
    before = {name: _file_state(_store(tmp_path, name)) for name in ("eng", "finance")}
    _break_cache(tmp_path, recorder)

    code, out, err = _run(capsys, "build")

    assert _links(tmp_path, "eng") == {recorder: None}
    assert _links(tmp_path, "finance") == {notes: None}
    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {recorder}")
    assert not any("duplicate" in text for text in out)
    assert {name: _file_state(_store(tmp_path, name)) for name in before} == before
    assert _pairs(tmp_path) == []


def _set_manifest(tmp_path: Path, sql: str, params: tuple) -> None:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        with conn:
            conn.execute(sql, params)
    finally:
        conn.close()


def _build_after_exclusion(
    tmp_path: Path, monkeypatch, capsys, variant: str, other: str, fail: str | None = None
) -> tuple[int, list[str], list[str]]:
    """Exclude `other`, then build as `variant`: removal_only, full or failed_write.

    A failed write makes the insert of meeting `fail` raise, so the fallback runs.
    """
    assert _run(capsys, "review", other, "--exclude")[0] == 0
    if variant == "removal_only":
        return _run(capsys, "build", "--collection", "finance")
    if variant == "full":
        return _run(capsys, "build")
    real_insert = mnv.build.insert_meeting

    def failing_insert(*args, **kwargs):
        if args[1] == fail:
            raise StoreError("injected failure")
        return real_insert(*args, **kwargs)

    # Not `monkeypatch.undo()`: it would also undo `chdir` and `MNV_EMBEDDER=hash`.
    with monkeypatch.context() as patch:
        patch.setattr(mnv.build, "insert_meeting", failing_insert)
        return _run(capsys, "build")


@pytest.mark.parametrize("variant", ["removal_only", "full"])
def test_reader_change_keeps_the_stored_link(tmp_path, monkeypatch, capsys, variant):
    """COL-005, COL-006 (ticket #104, verify gap P8): a meeting whose bytes did not change
    is not rewritten, so detection uses the text the store keeps. A new reader on its
    source changes the text a fresh parse gives, but no link."""
    _project(tmp_path, monkeypatch)
    words = synthetic_words(1)
    # Jaccard 0.5025 as speaker lines and 0.4611 as paragraphs; the threshold is 0.5.
    _copy_in_notes(tmp_path, words, replace_every(words, 9, "n"))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(3))
    _sync_and_build(capsys)
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    notes = _meeting_id(tmp_path, "notes")
    before = _links(tmp_path, "eng")
    assert sorted(target is None for target in before.values()) == [False, True, True]
    stored = _content(tmp_path, "eng", notes)
    config = tmp_path / "mnv.yaml"
    config.write_text(
        config.read_text(encoding="utf-8").replace(
            "notes: {type: folder, path: notes}",
            "notes: {type: folder, path: notes, format: paragraphs}",
        ),
        encoding="utf-8",
    )
    assert _run(capsys, "sync")[0] == 0
    assert _manifest(tmp_path, "SELECT format FROM files WHERE meeting_id = ?", (notes,)) == [
        ("paragraphs",)
    ]

    code, out, err = _build_after_exclusion(tmp_path, monkeypatch, capsys, variant, other)

    assert (code, err) == (0, [])
    assert f"{other}: removed" in out
    before.pop(other)
    assert _links(tmp_path, "eng") == before
    assert not any("duplicate" in line for line in out)
    assert _content(tmp_path, "eng", notes) == stored


@pytest.mark.parametrize("variant", ["removal_only", "full", "failed_write"])
@pytest.mark.parametrize("suffix", [".srt", ".md"])
def test_suffix_rename_to_txt_keeps_the_stored_link(
    tmp_path, monkeypatch, capsys, suffix, variant
):
    """COL-005, COL-006 (ticket #104, verify gap P5r): a copy dated only by its stored file
    name is renamed to `.txt` with the same bytes and no Drive created time. Sync then moves
    its cache to `.txt`. It is not a Google Doc export, so the stored name still dates it."""
    _project(tmp_path, monkeypatch)
    if suffix == ".md":
        config = tmp_path / "mnv.yaml"
        config.write_text(
            config.read_text(encoding="utf-8").replace(
                "notes: {type: folder, path: notes}",
                "notes: {type: folder, path: notes, suffixes: [.md]}",
            ),
            encoding="utf-8",
        )
    words = synthetic_words(1)
    name = "2026-11-03-design-review" + suffix
    write_meeting(tmp_path / "recorder" / MEETING_NAME, words)
    write_meeting(tmp_path / "notes" / name, replace_every(words, 10, "n"))
    write_meeting(tmp_path / "recorder" / "2026-11-05-other.txt", synthetic_words(3))
    _sync_and_build(capsys)
    other = _meeting_id(tmp_path, "recorder", "2026-11-05-other.txt")
    notes = _meeting_id(tmp_path, "notes", name)
    before = _links(tmp_path, "eng")
    assert sorted(target is None for target in before.values()) == [False, True, True]
    fail = None
    if variant == "failed_write":
        write_meeting(tmp_path / "recorder" / "2026-11-06-new.txt", synthetic_words(5))
        assert _run(capsys, "sync")[0] == 0
        fail = _meeting_id(tmp_path, "recorder", "2026-11-06-new.txt")
    stored = _content(tmp_path, "eng", notes)
    # The update `mnv sync` makes on a Drive rename to `.txt` with unchanged bytes: the
    # new name, and the cache copy under the new suffix (sources.py).
    ((cache_path, created),) = _manifest(
        tmp_path, "SELECT cache_path, created_time FROM files WHERE meeting_id = ?", (notes,)
    )
    assert created is None
    moved = cache_path[: -len(suffix)] + ".txt"
    (tmp_path / ".mnv" / cache_path).rename(tmp_path / ".mnv" / moved)
    _set_manifest(
        tmp_path,
        "UPDATE files SET name = ?, cache_path = ? WHERE meeting_id = ?",
        ("2026-11-03-design-review.txt", moved, notes),
    )

    code, out, err = _build_after_exclusion(tmp_path, monkeypatch, capsys, variant, other, fail)

    if variant == "failed_write":
        assert (code, err) == (1, ["mnv: error: injected failure. Check the meeting and configuration."])
    else:
        assert (code, err) == (0, [])
    assert f"{other}: removed" in out
    before.pop(other)
    assert _links(tmp_path, "eng") == before
    assert not any("duplicate" in line for line in out)
    assert _content(tmp_path, "eng", notes) == stored
