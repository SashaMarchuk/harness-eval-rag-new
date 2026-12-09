import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.store import STORE_FILE

DATA = Path(__file__).resolve().parents[1] / "data"
MNV = Path(sys.executable).with_name("mnv")
BATCH = ["batch job opened a connection per row", "--layer", "utterance", "--limit", "1"]
BATCH_ID = "2026-11-17-incident-retro#u0002"


@pytest.fixture
def store(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    return tmp_path / "index"


def test_batch_job_console(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    subprocess.run(
        [MNV, "ingest", str(DATA), "--embedder", "hash"], check=True, capture_output=True
    )
    result = subprocess.run([MNV, "semantic", *BATCH], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    (line,) = result.stdout.splitlines()
    assert line.split("\t")[:3] == ["1", "utterance", BATCH_ID]


def test_stored_hash_overrides_environment(store, monkeypatch, capsys):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *a, **kw: pytest.fail("loaded model"))
    assert main(["semantic", *BATCH]) == 0
    assert BATCH_ID in capsys.readouterr().out
    assert main(["semantic", "billing"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 5


def test_meeting_sample_in_custom_store(store, capsys):
    custom = store.rename(store.with_name("custom"))
    assert main(["semantic", "status page", "--layer", "meeting", "--store", str(custom)]) == 0
    rows = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == 3
    assert all(row[1] == "meeting" for row in rows)
    assert rows[0][2] == "2026-11-17-incident-retro"


@pytest.mark.parametrize(
    ("layer", "sql"),
    [
        ("utterance", "SELECT utterance_id, start_seconds, speaker, text FROM utterances"),
        ("segment", "SELECT segment_id, start_seconds, speakers, text FROM segments"),
        ("meeting", "SELECT meeting_id, 0, title, summary FROM meetings"),
    ],
)
def test_result_fields(store, capsys, layer, sql):
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as conn:
        source = sorted(conn.execute(sql).fetchall())
    assert main(["semantic", "the", "--layer", layer, "--limit", "20"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == min(20, len(source))
    for rank, (line, (item_id, start, label, text)) in enumerate(zip(lines, source), 1):
        if layer == "segment":
            label = ", ".join(label)
        assert line.split("\t") == [
            str(rank),
            layer,
            item_id,
            "0.000",
            f"{start // 3600:02}:{start // 60 % 60:02}:{start % 60:02}",
            label,
            text[:160],
        ]
    if layer == "segment":
        assert any(len(text) > 160 and text[159:161].isalpha() for _, _, _, text in source)


def test_all_layers_share_tie_order_and_limit(store, capsys):
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as conn:
        ids = sorted(
            row[0]
            for row in conn.execute(
                "SELECT utterance_id FROM utterances UNION ALL SELECT segment_id FROM segments "
                "UNION ALL SELECT meeting_id FROM meetings"
            ).fetchall()
        )
    for options, limit in [([], 5), (["--layer", "all"], 5), (["--limit", "20"], 20)]:
        assert main(["semantic", "the", *options]) == 0
        assert [line.split("\t")[2] for line in capsys.readouterr().out.splitlines()] == ids[:limit]


def test_global_scores_before_rounding(store, capsys):
    vector = HashEmbedder().embed(["billing"])[0]
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        for table, score in [("utterances", 0.1252), ("meetings", 0.1251), ("segments", -0.75)]:
            conn.execute(f"UPDATE {table} SET embedding = ?", [(score * vector).tolist()])
        conn.execute("DELETE FROM utterances WHERE utterance_id != ?", [BATCH_ID])
    assert main(["semantic", "billing", "--limit", "20"]) == 0
    rows = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert [(r[1], r[3]) for r in rows] == (
        [("utterance", "0.125")] + [("meeting", "0.125")] * 3 + [("segment", "-0.750")] * 6
    )


def test_pinned_backend_resolution(store, monkeypatch):
    from mnv import semantic

    with duckdb.connect(str(store / STORE_FILE)) as conn:
        conn.execute(
            "UPDATE store_info SET value = ? WHERE key = 'embedder'", [Model2VecEmbedder.name]
        )
    requested = []

    def fake_backend(alias, *, quiet):
        assert not quiet
        requested.append(alias)
        return HashEmbedder()

    monkeypatch.setattr(semantic, "get_embedder", fake_backend)
    assert main(["semantic", "billing"]) == 0
    assert requested == ["model2vec"]


@pytest.mark.parametrize(
    "args",
    [
        ["billing", "--limit", "0"],
        ["billing", "--limit", "21"],
        ["billing", "--limit", "abc"],
        ["billing", "--layer", "words"],
        ["  "],
    ],
)
def test_invalid_arguments_before_store(tmp_path, monkeypatch, capsys, args):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as error:
        main(["semantic", *args])
    assert error.value.code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "usage: mnv semantic" in err
    assert not list(tmp_path.iterdir())


def test_missing_store(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["semantic", "billing"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1 and "mnv ingest" in err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("bad_schema", [True, False])
def test_unusable_store(store, capsys, bad_schema):
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        if bad_schema:
            conn.execute("DROP TABLE store_info")
        else:
            conn.execute("UPDATE store_info SET value = 'unknown' WHERE key = 'embedder'")
    assert main(["semantic", "billing"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1 and err.startswith("mnv: error:")


def test_transcript_control_characters(store, capsys):
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        conn.execute(
            "UPDATE meetings SET title = ?, summary = ?", ["one\ttwo\u2028three", "a\nb\x1bc\u2029d"]
        )
    assert main(["semantic", "billing", "--layer", "meeting"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    assert all(line.split("\t")[5:] == ["one two three", "a b c d"] for line in lines)
