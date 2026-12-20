"""Offline extraction replay for the synthetic enrich/meeting.txt fixture."""

import json
from contextlib import closing

import duckdb
import numpy as np
import pytest
from test_enrich_cli import FIXTURES, REPLIES, calls, change_model, setup_project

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


def test_item_person_and_shape_checks_are_local(tmp_path, monkeypatch, capsys, offline_network):
    reply = {**REPLIES["segment"], "items": [
        {"type": "commitment", "first_utterance": 1, "last_utterance": 1,
         "who": "Priya", "what": "Write the manual", "due_date": None},
        {"type": "quote", "first_utterance": 1, "last_utterance": 1,
         "speaker": "X", "text": "Priya will write the manual."},
        "invalid",
        {"type": "decision", "first_utterance": True, "last_utterance": 1, "text": "Write it"},
    ]}
    store = setup_project(tmp_path, monkeypatch, capsys,
        {"release.txt": "Anna: Priya will write the manual.\n"},
        [reply, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    out, err = capsys.readouterr()
    assert not err
    assert "release: 3 items dropped" in out
    assert "item 2: quote speaker does not occur in meeting" in out
    assert "item 3: item must be an object" in out
    assert "item 4: missing or invalid utterance range" in out
    assert len(calls(tmp_path)) == 2
    assert [(row[3], row[6]) for row in read_items(store)] == [("commitment", "Priya")]


def read_items(store):
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        return conn.execute("SELECT * FROM items ORDER BY item_id").fetchall()


def test_item_embedding_failure_preserves_previous_publication(
    tmp_path, monkeypatch, capsys, offline_network,
):
    from mnv.providers import ProviderError

    store = setup_project(tmp_path, monkeypatch, capsys,
        {"release.txt": (FIXTURES / "meeting.txt").read_text()},
        [REPLIES["mixed"], REPLIES["meeting"]] * 2)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    before = store.read_bytes()
    change_model(tmp_path)
    embed = HashEmbedder.embed

    def fail_on_items(self, texts):
        if "Release on Friday" in texts:
            raise ProviderError("item embedding failed")
        return embed(self, texts)

    monkeypatch.setattr(HashEmbedder, "embed", fail_on_items)
    assert main(["enrich"]) == 1
    assert "item embedding failed" in capsys.readouterr().err
    assert store.read_bytes() == before
    assert not list(store.parent.glob("*.tmp*"))


def test_dates_and_stable_item_ids(tmp_path, monkeypatch, capsys, offline_network):
    reply = json.loads((FIXTURES / "due-dates.json").read_text())
    # Include a duplicate in the same response, then replace with a smaller set
    # whose normalized quote is identical to the previously stored quote.
    reply["items"].append(reply["items"][0])
    replacement = {**reply, "items": [
        {**reply["items"][4], "text": "The launch is ready."},
        reply["items"][0],
    ]}
    store = setup_project(tmp_path, monkeypatch, capsys,
        {"release.txt": (FIXTURES / "meeting.txt").read_text()},
        [reply, REPLIES["meeting"], reply, REPLIES["meeting"], replacement, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    out, err = capsys.readouterr()
    assert not err
    assert "release: 4 items dropped" in out
    assert "item 6: quote is not in cited utterances" in out
    assert "item 7: missing or invalid utterance range" in out
    assert "item 8: utterance range outside meeting" in out
    assert "item 9: utterance range outside meeting" in out
    first = read_items(store)
    assert len(first) == 5
    dates = {(row[4], row[5]): json.loads(row[7]) for row in first if row[3] == "commitment"}
    assert {key: value["due_date"] for key, value in dates.items()} == {
        (2, 2): "2026-11-06", (1, 2): None, (2, 3): None, (1, 3): None,
    }
    assert all(fields["due_phrase"] == "by Friday" for fields in dates.values())
    assert dates[(1, 2)]["to_whom"] == "Anna"
    change_model(tmp_path)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    assert read_items(store) == first
    change_model(tmp_path)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    final = read_items(store)
    assert {row[0] for row in final} == {
        row[0] for row in first if row[3] == "quote" or (row[4], row[5]) == (2, 2)
    }
    assert len(final) == 2
    assert next(row[8] for row in final if row[3] == "quote") == "The launch is ready."


@pytest.mark.parametrize("remove", [False, True])
def test_build_cleans_items_by_meeting(tmp_path, monkeypatch, capsys, offline_network, remove):
    first = (FIXTURES / "meeting.txt").read_text()
    second = "Omar: Write the manual.\n"
    reply = {**REPLIES["segment"], "items": [
        {"type": "decision", "first_utterance": 1, "last_utterance": 1, "text": "Write the manual."},
    ]}
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": first, "a-b.txt": second},
        [REPLIES["mixed"], REPLIES["meeting"], reply, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    capsys.readouterr()
    before = read_items(store)
    assert len(before) == 4
    target = tmp_path / "meetings" / "eng" / "a.txt"
    if remove:
        target.unlink()
    else:
        target.write_text("Anna: Release on Monday now.\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert not capsys.readouterr().err
    assert read_items(store) == [row for row in before if row[1] == "a-b"]
