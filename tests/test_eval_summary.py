"""Offline checks for summary evaluation."""

import duckdb
import pytest

from mnv import role_contracts, summary_eval
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.eval import EvalError
from mnv.find import store_ref
from mnv.store import STORE_FILE, create_store_schema


@pytest.fixture
def store(tmp_path):
    embedder = HashEmbedder()
    with duckdb.connect(str(tmp_path / STORE_FILE)) as conn:
        create_store_schema(conn, embedder, None)
        for meeting in ("launch", "other"):
            conn.execute(
                "INSERT INTO meetings VALUES (?, ?, NULL, [], NULL, 'Extractive', [], [], "
                "'source', 'digest', NULL, ?)",
                [meeting, meeting, embedder.embed_query("Extractive").tolist()],
            )
        conn.execute("CREATE TABLE meeting_notes(meeting_id VARCHAR, summary VARCHAR)")
        conn.execute("INSERT INTO meeting_notes VALUES ('launch', 'Ship Friday.')")
    return store_ref(tmp_path)


def test_coverage(store, monkeypatch):
    config = load_config()
    points = ["Ship", "Friday", "Release", "Monday"]
    seen = []

    def judge(rubric, statement, texts, *, config):
        seen.append((rubric, statement, texts))
        return {"verdict": int(statement != "Monday")}

    monkeypatch.setattr(role_contracts, "judge", judge)
    row = {"meeting_id": "launch", "key_points": points}
    assert summary_eval.valid_row(row)
    assert summary_eval.score_row(row, config, [store], {})["coverage"] == 0.75
    assert seen == [("expressed", point, ["Ship Friday."]) for point in points]


@pytest.mark.parametrize("row", [
    None, {}, {"meeting_id": " ", "key_points": []},
    {"meeting_id": "launch", "key_points": "text"},
    {"meeting_id": "launch", "key_points": [" "]},
    {"meeting_id": "launch", "key_points": [False]},
])
def test_invalid_row(row):
    assert not summary_eval.valid_row(row)


def test_undefined_coverage(store):
    empty = {"meeting_id": "launch", "key_points": []}
    assert summary_eval.valid_row(empty)
    assert summary_eval.score_row(empty, load_config(), [store], {})["coverage"] is None
    missing = {"meeting_id": "other", "key_points": ["Release"]}
    assert summary_eval.score_row(missing, load_config(), [store], {})["coverage"] is None


def test_meeting_resolution(store):
    row = {"meeting_id": "launch", "key_points": []}
    with pytest.raises(EvalError, match="ambiguous"):
        summary_eval.score_row(row, load_config(), [store, store], {})
    with pytest.raises(EvalError, match="unknown"):
        summary_eval.score_row({**row, "meeting_id": "unknown"}, load_config(), [store], {})
