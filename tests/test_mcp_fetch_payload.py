from importlib.util import find_spec

import duckdb
import pytest

from mnv.store import STORE_FILE, ingest

INCIDENT_UTTERANCE = "2026-11-17-incident-retro#u0002"
ROW_QUERIES = {
    "meeting": "SELECT * EXCLUDE (embedding) FROM meetings WHERE meeting_id = ?",
    "segment": "SELECT * EXCLUDE (embedding) FROM segments WHERE segment_id = ?",
    "utterance": "SELECT * EXCLUDE (embedding) FROM utterances WHERE utterance_id = ?",
}


def _stored_item(connection, layer, item_id):
    cursor = connection.execute(ROW_QUERIES[layer], [item_id])
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, cursor.fetchone(), strict=True), id=item_id, layer=layer)


@pytest.fixture
def quoted_transcript_store(tmp_path):
    meeting_id = "Omar's ordering"
    source = tmp_path / f"{meeting_id}.vtt"
    cue_times = [30, 10, 20, 33, 31, 32, 36, 34, 35, 39, 37, 38, 40]
    long_text = "The quarterly review covered priorities for deployment and support. " * 4
    cues = [
        f"00:00:{start:02}.000 --> 00:00:{start:02}.500\n<v Omar>{long_text}Turn {n}"
        for n, start in enumerate(cue_times, start=1)
    ]
    source.write_text("WEBVTT\n\n" + "\n\n".join(cues), encoding="utf-8")
    store = tmp_path / "quoted-store"
    ingest(source, store, embedder_name="hash")
    with duckdb.connect(str(store / STORE_FILE)) as connection:
        suffix = "\nSecond line."
        connection.execute("UPDATE meetings SET summary = summary || ?", [suffix])
        connection.execute("UPDATE segments SET text = text || ?", [suffix])
        connection.execute("UPDATE utterances SET text = text || ?", [suffix])
    return store, meeting_id


def test_fetch_payload_plain_item(retrieval_store, quoted_transcript_store):
    assert find_spec("mnv.mcp_fetch") is not None, "The fetch handler is unavailable"
    from mnv.mcp_fetch import fetch_payload

    with duckdb.connect(str(retrieval_store / STORE_FILE), read_only=True) as connection:
        omar = _stored_item(connection, "utterance", INCIDENT_UTTERANCE)
    assert omar["speaker"] == "Omar"
    assert omar["start_seconds"] == 13
    assert fetch_payload(retrieval_store, INCIDENT_UTTERANCE) == {
        "item": omar, "parent": None, "children": []
    }

    store, meeting_id = quoted_transcript_store
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as connection:
        meeting = _stored_item(connection, "meeting", meeting_id)
        segment = _stored_item(connection, "segment", meeting["segment_ids"][0])
        utterance = _stored_item(connection, "utterance", segment["utterance_ids"][0])
    assert meeting["date"] is None
    for item, text_field in [(meeting, "summary"), (segment, "text"), (utterance, "text")]:
        assert len(item[text_field]) > 160
        assert "\n" in item[text_field]
        assert fetch_payload(store, item["id"]) == {"item": item, "parent": None, "children": []}


def test_fetch_payload_errors(retrieval_store, tmp_path):
    from mnv.mcp_fetch import fetch_payload

    with pytest.raises(LookupError, match=r"^not found: .*no-such-meeting#u0001"):
        fetch_payload(retrieval_store, "no-such-meeting#u0001")
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass

    fetch_payload(retrieval_store, INCIDENT_UTTERANCE)
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass

    with pytest.raises(ValueError, match=r"^invalid: "):
        fetch_payload(tmp_path / "missing-store", INCIDENT_UTTERANCE, "ancestors")
    with pytest.raises(duckdb.Error):
        fetch_payload(tmp_path / "missing-store", INCIDENT_UTTERANCE)
