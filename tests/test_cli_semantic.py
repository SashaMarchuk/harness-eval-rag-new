import subprocess
import sys
from pathlib import Path

import duckdb
import httpx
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
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    return tmp_path / "mnv-home"


def test_batch_job_console(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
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


def test_no_windows_on_format_2_store(store, capsys):
    """SEM-001 "No windows": `mnv semantic` never prints a window, even on a store that holds
    windows; only `mnv find` searches them (D-07)."""
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as conn:
        info = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
        (window_count,) = conn.execute("SELECT count(*) FROM windows").fetchone()
    assert info["format_version"] == "2"
    assert window_count >= 1

    runs = [["semantic", "status"]] + [
        ["semantic", "status", "--layer", layer, "--limit", "20"]
        for layer in ("utterance", "segment", "meeting", "all")
    ]
    for args in runs:
        assert main(args) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines, args
        for line in lines:
            fields = line.split("\t")
            assert fields[1] in {"utterance", "segment", "meeting"}, line
            assert "#w" not in fields[2], line

    assert main(["semantic", "status"]) == 0
    first = capsys.readouterr().out
    assert main(["semantic", "status"]) == 0
    assert capsys.readouterr().out == first


def test_global_scores_before_rounding(store, capsys):
    vector = HashEmbedder().embed(["billing"])[0]
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        for table, score in [("utterances", 0.1252), ("meetings", 0.1251), ("segments", -0.75)]:
            conn.execute(f"UPDATE {table} SET embedding = ?", [(score * vector).tolist()])
        conn.execute("DELETE FROM utterances WHERE utterance_id != ?", [BATCH_ID])
        (segment_count,) = conn.execute("SELECT count(*) FROM segments").fetchone()
    assert segment_count == 3  # LAY-006: one segment per sample meeting
    assert main(["semantic", "billing", "--limit", "20"]) == 0
    rows = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert [(r[1], r[3]) for r in rows] == (
        [("utterance", "0.125")]
        + [("meeting", "0.125")] * 3
        + [("segment", "-0.750")] * segment_count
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


@pytest.mark.parametrize(("case", "diagnostic"), [
    pytest.param("success", None, id="success"),
    pytest.param("missing-role", "requires an openai embed role", id="missing-role"),
    pytest.param("model", "store uses openai:remote:small:3", id="model"),
    pytest.param("metadata", "inconsistent dimension metadata", id="metadata"),
    pytest.param("probe", "dimension 3, but provider returned dimension 4", id="probe"),
    pytest.param("provider", "embed embeddings: HTTP 401", id="provider"),
])
def test_remote_semantic_uses_stored_identity_and_query_prefix(
    tmp_path, monkeypatch, capsys, openai_transport, case, diagnostic,
):
    cwd = tmp_path / "working"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    secret = "synthetic-semantic-credential"
    monkeypatch.setenv("TEST_SEMANTIC_KEY", secret)
    config = tmp_path / "selected.yaml"
    config.write_text(
        "language: {mode: multilingual}\nmodels:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: remote:small\n"
        "    api_key_env: TEST_SEMANTIC_KEY\n"
        "    query_prefix: 'question: '\n    document_prefix: 'passage: '\n",
        encoding="utf-8",
    )
    source = cwd / "synthetic.txt"
    source.write_text("[00:00:04] Ada: raised a billing issue\n", encoding="utf-8")

    def response(width=3):
        return httpx.Response(200, json={"data": [
            {"index": 0, "embedding": [2] + [0] * (width - 1)},
        ]})

    query_responses = []
    if case in {"success", "probe", "provider"}:
        query_responses.append(response(4 if case == "probe" else 3))
    if case == "success":
        query_responses.append(response())
    if case == "provider":
        query_responses.append(httpx.Response(401, content=secret))
    fake = openai_transport(*(response() for _ in range(4)), *query_responses)
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    config_args = ["--config", str(config)]
    assert main([*config_args, "ingest", source.name, "--embedder", "openai"]) == 0
    capsys.readouterr()
    if case == "model":
        text = config.read_text(encoding="utf-8").replace("remote:small", "remote:large")
        config.write_text(text, encoding="utf-8")
    if case == "metadata":
        with duckdb.connect(str(tmp_path / "mnv-home" / STORE_FILE)) as conn:
            conn.execute("UPDATE store_info SET value = '4' WHERE key = 'dimension'")
    if case == "missing-role":
        config_args = []

    result = main([*config_args, "semantic", "find billing", "--layer", "utterance"])
    captured = capsys.readouterr()
    if diagnostic is None:
        assert result == 0, captured.err
        assert captured.err == ""
        assert captured.out.splitlines() == [
            "1\tutterance\tsynthetic#u0001\t1.000\t00:00:04\tAda\traised a billing issue",
        ]
    else:
        assert result == 1
        assert captured.out == ""
        (error,) = captured.err.splitlines()
        assert error.startswith("mnv: error:")
        assert diagnostic in error
    assert secret not in captured.err and secret not in captured.out

    requests = fake.requests[4:]
    expected_inputs = []
    if query_responses:
        expected_inputs.append(["dimension probe"])
    if len(query_responses) == 2:
        expected_inputs.append(["question: find billing"])
    assert [request["body"]["input"] for request in requests] == expected_inputs
    assert all(request["authorized"] for request in requests)
    assert all(request["body"]["model"] == "remote:small" for request in requests)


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
    assert "Check mnv semantic --help." in err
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


def _rows_by_id(out):
    return {fields[2]: fields for fields in (line.split("\t") for line in out.splitlines())}


def test_reader_nulls_flow_from_ingest_to_semantic(tmp_path, monkeypatch, capsys):
    """ING-002: a speakerless cue and untimed paragraphs are stored as NULL, never as the
    display word or a fake 0, and mnv semantic shows them as Unknown and --:--:--."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "retro.vtt").write_text(
        "WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nJust text\n", encoding="utf-8"
    )
    (folder / "notes.txt").write_text(
        "Quarterly zebra budget planning.\n\nHiring roadmap for zebra teams.\n", encoding="utf-8"
    )

    assert main(["ingest", str(folder), "--embedder", "hash"]) == 0
    capsys.readouterr()

    assert main(["semantic", "just text", "--layer", "utterance", "--limit", "1"]) == 0
    (line,) = capsys.readouterr().out.splitlines()
    assert line.split("\t")[1:3] == ["utterance", "retro#u0001"]
    assert line.split("\t")[4:] == ["00:00:05", "Unknown", "Just text"]

    assert main(["semantic", "zebra", "--layer", "utterance", "--limit", "20"]) == 0
    rows = _rows_by_id(capsys.readouterr().out)
    for item_id, text in [
        ("notes#u0001", "Quarterly zebra budget planning."),
        ("notes#u0002", "Hiring roadmap for zebra teams."),
    ]:
        assert rows[item_id][4:] == ["--:--:--", "Unknown", text]

    assert main(["semantic", "zebra", "--layer", "segment", "--limit", "20"]) == 0
    rows = _rows_by_id(capsys.readouterr().out)
    assert rows["notes#s01"][4:6] == ["--:--:--", "Unknown"]
    assert rows["retro#s01"][4:6] == ["00:00:05", "Unknown"]

    with duckdb.connect(str(tmp_path / "mnv-home" / STORE_FILE), read_only=True) as conn:
        assert conn.execute(
            "SELECT utterance_id, speaker, start_seconds FROM utterances ORDER BY 1"
        ).fetchall() == [
            ("notes#u0001", None, None),
            ("notes#u0002", None, None),
            ("retro#u0001", None, 5),
        ]
        assert conn.execute(
            "SELECT segment_id, start_seconds, last_start_seconds, speakers FROM segments "
            "ORDER BY 1"
        ).fetchall() == [("notes#s01", None, None, [None]), ("retro#s01", 5, 5, [None])]
        assert conn.execute(
            "SELECT meeting_id, participants, duration_seconds FROM meetings ORDER BY 1"
        ).fetchall() == [("notes", [None], None), ("retro", [None], 5)]
