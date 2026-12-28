"""Offline ingest lifetime, transaction and recovery checks."""

import weakref
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv import local_translation, store
from mnv.config import load_config

SOURCE = "La próxima reunión será el lunes por la mañana"
REPLY = "The next meeting will be on Monday morning"
DB = Path("index/layers.duckdb")


@pytest.fixture
def translator(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("meetings").mkdir()
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    calls = []

    def batch(texts):
        calls.extend(texts)
        return [REPLY] * len(texts)

    def translate(text):
        return batch([text])[0]

    translate.batch = batch
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: translate)
    return calls


def write(name, *texts):
    path = Path("meetings", f"{name}.txt")
    path.write_text("".join(f"Ada: {text}\n" for text in texts))
    return path


def ingest(path=Path("meetings")):
    return store.ingest(path, DB.parent, "hash", config=load_config())


@pytest.mark.parametrize(("mode", "limit"), [("english", 32), ("multilingual", 1)])
def test_live_parsed_meetings(translator, monkeypatch, mode, limit):
    Path("mnv.yaml").write_text(f"language: {{mode: {mode}}}\n")
    for index in range(70):
        write(f"team{index:02}", f"{SOURCE} {index}")
    parse = store._parse
    parsed = []
    peak = 0

    def track(*args):
        nonlocal peak
        transcript = parse(*args)
        parsed.append(weakref.ref(transcript))
        peak = max(peak, sum(ref() is not None for ref in parsed))
        return transcript

    monkeypatch.setattr(store, "_parse", track)
    ingest()
    assert len(parsed) == 70
    assert peak <= limit
    assert all(ref() is None for ref in parsed)
    assert len(translator) == (70 if mode == "english" else 0)
    with closing(duckdb.connect(str(DB), read_only=True)) as conn:
        assert conn.execute("SELECT count(*) FROM meetings").fetchone() == (70,)


def test_rollback_after_first_group_keeps_translations(translator, monkeypatch):
    first = write("team00", SOURCE)
    ingest(first)
    translator.clear()
    for index in range(32):
        write(f"team{index:02}", f"{SOURCE} {index}")
    last = write("team32")
    inserted = []
    insert = store.insert_meeting

    def track(conn, meeting_id, *args, **kwargs):
        line = insert(conn, meeting_id, *args, **kwargs)
        inserted.append(meeting_id)
        return line

    monkeypatch.setattr(store, "insert_meeting", track)
    with pytest.raises(store.StoreError, match="team32.txt: no utterances"):
        ingest()
    assert len(inserted) == len(translator) == 32
    with closing(duckdb.connect(str(DB), read_only=True)) as conn:
        assert conn.execute("SELECT meeting_id, text_original FROM utterances").fetchall() == [
            ("team00", SOURCE)
        ]
    translator.clear()
    write(last.stem, f"{SOURCE} 32")
    ingest()
    assert translator == [f"{SOURCE} 32"]
    with closing(duckdb.connect(str(DB), read_only=True)) as conn:
        assert conn.execute("SELECT count(*) FROM meetings").fetchone() == (33,)


def test_changed_during_preflight_is_not_imported(translator, monkeypatch):
    path = write("team", SOURCE)
    read = store.read_bytes

    def edit_after_read(source, limits):
        raw = read(source, limits)
        write(source.stem, f"{SOURCE} changed")
        return raw

    monkeypatch.setattr(store, "read_bytes", edit_after_read)
    with pytest.raises(store.StoreError, match="changed during ingest: team.txt"):
        ingest(path)
    assert not DB.exists()
    assert not translator


def test_repeated_local_utterances_and_cached_progress(translator, capsys):
    path = write("team", *([SOURCE] * 201))
    store.ingest(path, DB.parent, "hash", config=load_config(), record=Path("recorded"))
    assert translator == [SOURCE]
    assert len(Path("recorded/replies.jsonl").read_text().splitlines()) == 1
    capsys.readouterr()
    ingest(write("second", *([SOURCE] * 201)))
    assert translator == [SOURCE]
    assert capsys.readouterr().err.splitlines() == [
        "Translated 100 utterances, 101 left, 0 files left",
        "Translated 200 utterances, 1 left, 0 files left",
    ]


def test_progress_across_groups(translator, capsys):
    ingest(write("team00", SOURCE))
    translator.clear()
    capsys.readouterr()
    for index in range(1, 33):
        write(f"team{index:02}", *(f"{SOURCE} {index} {n}" for n in range(3)))
    for index in range(33, 65):
        text = SOURCE if index <= 36 else f"{SOURCE} {index} a. {SOURCE} {index} b."
        write(f"team{index:02}", text)
    for index in range(65, 71):
        write(f"team{index:02}", f"{SOURCE} {index}")
    lines = ingest()
    assert lines[0] == "team00: unchanged"
    assert [line.split(":")[0] for line in lines[:71]] == [f"team{n:02}" for n in range(71)]
    assert len(translator) == 96 + 28 * 2 + 6
    assert capsys.readouterr().err.splitlines() == [
        "Translated 100 utterances, 28 left, 6 files left"
    ]
    with closing(duckdb.connect(str(DB), read_only=True)) as conn:
        assert conn.execute(
            "SELECT count(*) FROM utterances WHERE text = ?", [f"{REPLY} {REPLY}"]
        ).fetchone() == (28,)


def test_reingest_old_english_meeting(translator, monkeypatch):
    short = "Vamos a ver"
    path = write("team", SOURCE, short)
    with monkeypatch.context() as old:
        old.setattr(local_translation, "ADAPTER_VERSION", local_translation.ADAPTER_VERSION - 1)
        ingest(path)
    assert translator == [short, SOURCE]
    with closing(duckdb.connect(str(DB))) as conn:
        conn.execute("DELETE FROM store_info WHERE key = ?", [store.POLICY_PREFIX + "team"])
        conn.execute("UPDATE utterances SET text = text_original, language = 'en' WHERE position = 2")
    # A separate meeting supplies a compatible cache entry for the first utterance.
    ingest(write("cached", SOURCE))
    translator.clear()
    assert ingest(path)[0].startswith("team: 2 utterances")
    assert translator == [short]
    with closing(duckdb.connect(str(DB), read_only=True)) as conn:
        assert conn.execute(
            "SELECT text_original, text, language FROM utterances "
            "WHERE meeting_id = 'team' ORDER BY position"
        ).fetchall() == [(SOURCE, REPLY, "es"), (short, REPLY, "es")]
    assert ingest(path)[0] == "team: unchanged"
    assert translator == [short]

def test_missing_extra_groups(translator, monkeypatch):
    Path("mnv.yaml").write_text("{}")

    def missing():
        raise local_translation.MissingExtra("missing")

    monkeypatch.setattr(local_translation, "check_runtime", missing)
    for index in range(35):
        write(f"team{index}", SOURCE, SOURCE)
    warnings = []
    lines = store.ingest(Path("meetings"), DB.parent, "hash", config=load_config(), warnings=warnings)
    assert len(warnings) == 1 and "70 utterances" in warnings[0]
    assert "translations failed: 70" in lines[-2]
    assert not translator
