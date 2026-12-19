"""Offline extraction replay for the synthetic enrich/meeting.txt fixture."""

import json
from contextlib import closing

import duckdb
import numpy as np
from test_enrich_cli import FIXTURES, REPLIES, calls, setup_project

from mnv.cli import main
from mnv.embeddings import HashEmbedder


def test_mixed_items(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys,
        {"release.txt": (FIXTURES / "meeting.txt").read_text()},
        [REPLIES["mixed"], REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    out, err = capsys.readouterr()
    assert not err
    assert "release: 3 items dropped" in out
    assert "release#s01 item 4: quote is not in cited utterances" in out
    assert "release#s01 item 5: utterance range outside meeting" in out
    assert "release#s01 item 6: commitment who does not occur in meeting" in out
    assert len(calls(tmp_path)) == 2
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        columns = conn.execute("DESCRIBE items").fetchall()
        assert [row[0] for row in columns] == [
            "item_id", "meeting_id", "segment_id", "type", "first_utterance",
            "last_utterance", "speaker", "fields", "text", "embedding",
        ]
        assert columns[7][1] == "JSON"
        rows = conn.execute("SELECT * FROM items ORDER BY first_utterance").fetchall()
        assert len(rows) == 3
        for row, expected in zip(rows, REPLIES["mixed"]["items"][:3], strict=True):
            assert row[1:6] == ("release", "release#s01", expected["type"],
                                expected["first_utterance"], expected["last_utterance"])
            assert row[6] == expected.get("speaker", expected.get("who"))
            fields = {key: value for key, value in expected.items()
                      if key not in ("type", "first_utterance", "last_utterance")}
            assert json.loads(row[7]) == fields
            assert row[8] == expected.get("text", expected.get("what"))
            np.testing.assert_allclose(row[9], HashEmbedder().embed([row[8]])[0])


def test_invalid_envelope_retries(tmp_path, monkeypatch, capsys, offline_network):
    segment = REPLIES["segment"]
    setup_project(tmp_path, monkeypatch, capsys,
        {"release.txt": (FIXTURES / "meeting.txt").read_text()},
        [{**segment, "items": {}}, segment, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    assert not capsys.readouterr().err
    assert "Correct the previous JSON reply" in calls(tmp_path)[1]
