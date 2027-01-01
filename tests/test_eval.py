import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import duckdb
import httpx
import pytest

from mnv.cli import main
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.eval import evaluate
from mnv.semantic import SemanticHit
from mnv.store import STORE_FILE

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FIXTURE = ROOT / "tests/eval/retrieval.json"
MNV = Path(sys.executable).with_name("mnv")
BATCH = {
    "question": "batch job opened a connection per row",
    "meeting_id": "2026-11-17-incident-retro",
    "utterance_id": "2026-11-17-incident-retro#u0002",
}
ALL_HITS = "utterance_hit@5: 1.00\nsegment_hit@3: 1.00\nmeeting_hit@1: 1.00\n"


def test_eval_console_with_file_override(tmp_path):
    subprocess.run(
        [MNV, "ingest", DATA, "--embedder", "hash"], cwd=tmp_path, check=True, capture_output=True
    )
    questions = tmp_path / "batch.json"
    questions.write_text(json.dumps([BATCH]), encoding="utf-8")

    result = subprocess.run(
        [MNV, "eval", "--file", questions], cwd=tmp_path, check=False, capture_output=True, text=True
    )

    assert result.stdout == ALL_HITS, result.stderr
    assert result.returncode == 0
    assert result.stderr == ""


@pytest.mark.parametrize("case", ["success", "metadata", "provider"])
def test_remote_eval_reuses_checked_query_backend(
    tmp_path, monkeypatch, capsys, openai_transport, case,
):
    data = tmp_path / "data"
    data.mkdir()
    for topic in ("billing", "status"):
        (data / f"{topic}.txt").write_text(f"[00:00:01] Ada: a {topic} update\n", encoding="utf-8")
    config = tmp_path / "selected.yaml"
    config.write_text(
        "language: {mode: multilingual}\nmodels:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: remote:small\n"
        "    query_prefix: 'query: '\n    document_prefix: 'passage: '\n",
        encoding="utf-8",
    )
    questions = tmp_path / "questions.json"
    questions.write_text(json.dumps([
        {"question": f"{topic} details {number}", "meeting_id": expected,
         "utterance_id": f"{expected}#u0001"}
        for number, (topic, expected) in enumerate([
            ("billing", "billing"), ("status", "status"), ("status", "billing"),
        ], 1)
    ]), encoding="utf-8")

    def respond(request):
        inputs = json.loads(request.content)["input"]
        return httpx.Response(200, json={"data": [
            {"index": index, "embedding": [1, 0, 0] if "billing" in text else [0, 1, 0]}
            for index, text in enumerate(inputs)
        ]})

    responses = [respond] * 7
    if case == "success":
        responses += [respond] * 4
    elif case == "provider":
        responses += [respond, respond, httpx.Response(401, content="upstream details to omit")]
    fake = openai_transport(*responses)
    client = httpx.Client
    closed = []
    monkeypatch.setattr(fake.transport, "close", lambda: closed.append(True))

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    store = tmp_path / "index"
    config_args = ["--config", str(config)]
    assert main([*config_args, "ingest", str(data), "--store", str(store), "--embedder", "openai"]) == 0
    capsys.readouterr()
    assert closed == [True]
    if case == "metadata":
        with duckdb.connect(str(store / STORE_FILE)) as conn:
            conn.execute("UPDATE store_info SET value = '4' WHERE key = 'dimension'")

    result = main([*config_args, "eval", "--file", str(questions), "--store", str(store)])
    captured = capsys.readouterr()
    expected_inputs = [
        ["dimension probe"], ["query: billing details 1"],
        ["query: status details 2"], ["query: status details 3"],
    ]
    if case == "success":
        assert result == 0, captured.err
        assert captured.err == ""
        assert captured.out == "utterance_hit@5: 1.00\nsegment_hit@3: 1.00\nmeeting_hit@1: 0.67\n"
    else:
        assert result == 1
        assert captured.out == ""
        (diagnostic,) = captured.err.splitlines()
        assert diagnostic.startswith("mnv: error:")
        if case == "metadata":
            assert "inconsistent dimension metadata" in diagnostic
            expected_inputs = []
        else:
            assert diagnostic == "mnv: error: embed embeddings: HTTP 401. Check the evaluation files and options."
            expected_inputs = expected_inputs[:3]
    assert [request["body"]["input"] for request in fake.requests[7:]] == expected_inputs
    assert len(closed) == (2 if expected_inputs else 1)


def test_eval_console_defaults_and_store_override(tmp_path):
    subprocess.run(
        [MNV, "ingest", DATA, "--embedder", "hash"], cwd=tmp_path, check=True, capture_output=True
    )
    default_fixture = tmp_path / FIXTURE.relative_to(ROOT)
    default_fixture.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE, default_fixture)
    questions = tmp_path / "batch.json"
    questions.write_text(json.dumps([BATCH]), encoding="utf-8")
    custom = tmp_path / "custom"
    subprocess.run(
        [MNV, "ingest", DATA / "2026-11-03-weekly-sync.txt", "--embedder", "hash", "--store", custom],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )

    def evaluate(*args):
        result = subprocess.run(
            [MNV, "eval", *args], cwd=tmp_path, check=False, capture_output=True, text=True
        )
        assert result.returncode == 0, result.stderr
        assert result.stderr == ""
        return result.stdout

    default = evaluate()
    assert default == evaluate("--file", default_fixture, "--store", tmp_path / "mnv-home")
    assert re.fullmatch(
        r"utterance_hit@5: [01]\.\d{2}\nsegment_hit@3: [01]\.\d{2}\nmeeting_hit@1: [01]\.\d{2}\n",
        default,
    )
    assert default != ALL_HITS
    assert evaluate("--file", questions) == ALL_HITS
    assert evaluate("--file", questions, "--store", custom) == (
        "utterance_hit@5: 0.00\nsegment_hit@3: 0.00\nmeeting_hit@1: 0.00\n"
    )


def test_fixture_matches_canonical_questions():
    relative = Path("retrieval-eval/spec.md")
    spec = ROOT / "openspec/changes/add-mcp-retrieval/specs" / relative
    if not spec.exists():
        spec = ROOT / "openspec/specs" / relative
    scenario = spec.read_text(encoding="utf-8").split("#### Scenario: The questions\n", 1)[1]
    scenario = scenario.split("\n#### ", 1)[0]
    entries = re.findall(r"^\s*(\d+)\. `([^`]+)` -> `([^`]+)`$", scenario, re.MULTILINE)
    assert [int(number) for number, _, _ in entries] == list(range(1, 21))

    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(rows) == len(entries)
    for (number, question, utterance_id), row in zip(entries, rows, strict=True):
        expected = {
            "question": question,
            "meeting_id": utterance_id.split("#", 1)[0],
            "utterance_id": utterance_id,
        }
        assert row == expected, f"question {number}"


def test_layer_cutoffs_stored_parent_and_partial_store(tmp_path, monkeypatch):
    from mnv import eval as retrieval_eval
    from mnv import semantic

    with duckdb.connect(str(tmp_path / STORE_FILE)) as conn:
        conn.execute("CREATE TABLE store_info (key VARCHAR, value VARCHAR)")
        conn.execute("INSERT INTO store_info VALUES ('embedder', ?)", [HashEmbedder.name])
        conn.execute("CREATE TABLE utterances (utterance_id VARCHAR, segment_id VARCHAR)")
        conn.executemany(
            "INSERT INTO utterances VALUES (?, ?)",
            [("m#u1", "parent-a"), ("m#u2", "parent-b"), ("other#u1", "other-parent")],
        )
    questions = tmp_path / "questions.json"
    questions.write_text(
        json.dumps([
            {"question": "at cutoff", "meeting_id": "m", "utterance_id": "m#u1"},
            {"question": "past cutoff", "meeting_id": "m", "utterance_id": "m#u1"},
            {"question": "wrong parent", "meeting_id": "m", "utterance_id": "m#u2"},
            {"question": "missing target", "meeting_id": "m", "utterance_id": "absent#missing"},
        ]),
        encoding="utf-8",
    )
    other_utterances = ["other#u1", "other#u2", "other#u3", "other#u4"]
    rankings = {
        "at cutoff": {
            "utterance": [*other_utterances, "m#u1", "m#u2"],
            "segment": ["other-parent", "parent-b", "parent-a"],
            "meeting": ["m", "other"],
        },
        "past cutoff": {
            "utterance": [*other_utterances, "m#u2", "m#u1"],
            "segment": ["other-parent", "parent-b", "other-parent-2", "parent-a"],
            "meeting": ["other", "m"],
        },
        "wrong parent": {
            "utterance": [*other_utterances, "m#u2"],
            "segment": ["other-parent", "parent-a", "other-parent-2", "parent-b"],
            "meeting": ["m", "other"],
        },
        "missing target": {
            "utterance": other_utterances,
            "segment": ["other-parent", "parent-a", "parent-b"],
            "meeting": ["m", "other"],
        },
    }

    backend = Mock()
    backend.embed_query.side_effect = lambda question: question
    loader = Mock(return_value=backend)

    def search(conn, question, layer, limit):
        assert Path(conn.execute("PRAGMA database_list").fetchone()[2]) == tmp_path / STORE_FILE
        assert limit == {"utterance": 5, "segment": 3, "meeting": 1}[layer]
        return [
            SemanticHit(layer, item_id, 0.0, 0, "", "", "m", None, None, None)
            for item_id in rankings[question][layer][:limit]
        ]

    monkeypatch.setattr(semantic, "get_embedder", loader)
    monkeypatch.setattr(retrieval_eval, "rank_vector", search)
    assert retrieval_eval.evaluate(questions, tmp_path) == (2 / 4, 1 / 4, 3 / 4)
    loader.assert_called_once_with("hash", quiet=True)
    assert [call.args[0] for call in backend.embed_query.call_args_list] == list(rankings)


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (None, "cannot read"),
        (b"\xff", "invalid UTF-8"),
        (b"{", "invalid JSON"),
        (b"{}", "non-empty array"),
        (b"[]", "non-empty array"),
        (b"[0]", "question, meeting_id and utterance_id"),
        (b'[{"question": "  ", "meeting_id": "m", "utterance_id": null}]', "non-empty strings"),
    ],
)
def test_eval_rejects_invalid_file(tmp_path, capsys, contents, message):
    questions = tmp_path / "questions.json"
    if contents is not None:
        questions.write_bytes(contents)

    assert main(["eval", "--file", str(questions)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    (line,) = err.splitlines()
    assert line.startswith("mnv: error:")
    assert message in line


def test_eval_missing_store(tmp_path, capsys):
    store = tmp_path / "missing"
    assert main(["eval", "--file", str(FIXTURE), "--store", str(store)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    (line,) = err.splitlines()
    assert line.startswith("mnv: error:")
    assert "run mnv ingest first" in line
    assert not store.exists()


def _ingest_sample(tmp_path, embedder, capsys):
    store = tmp_path / embedder
    result = main(["ingest", str(DATA), "--embedder", embedder, "--store", str(store)])
    captured = capsys.readouterr()
    assert result == 0, captured.err
    return store


def test_hash_thresholds(tmp_path, monkeypatch, capsys):
    store = _ingest_sample(tmp_path, "hash", capsys)
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(
        Model2VecEmbedder, "__init__", lambda *args, **kwargs: pytest.fail("loaded model2vec")
    )

    rates = evaluate(FIXTURE, store)

    assert rates.utterance >= 0.70, f"hash utterance_hit@5 was {rates.utterance}"
    assert rates.segment >= 0.80, f"hash segment_hit@3 was {rates.segment}"



def test_sample_segment_hit_is_one_on_format_2(tmp_path, capsys):
    """LAY-006 "The sample meetings": each sample meeting is one segment, so segment_hit@3 is 1.00."""
    store = _ingest_sample(tmp_path, "hash", capsys)

    rates = evaluate(FIXTURE, store)

    assert rates.segment == 1.0, f"hash segment_hit@3 was {rates.segment}"


@pytest.mark.model
def test_model2vec_thresholds(tmp_path, capsys):
    store = _ingest_sample(tmp_path, "model2vec", capsys)

    rates = evaluate(FIXTURE, store)

    assert rates.utterance >= 0.85, f"model2vec utterance_hit@5 was {rates.utterance}"
    assert rates.segment >= 0.90, f"model2vec segment_hit@3 was {rates.segment}"


@pytest.mark.model
def test_model2vec_console_streams(tmp_path):
    env = {**os.environ, "HF_HUB_OFFLINE": "1"}
    env.pop("HF_HUB_DISABLE_PROGRESS_BARS", None)
    default_fixture = tmp_path / FIXTURE.relative_to(ROOT)
    default_fixture.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE, default_fixture)
    subprocess.run(
        [MNV, "ingest", DATA, "--embedder", "model2vec"], cwd=tmp_path, env=env,
        check=True, capture_output=True,
    )

    def run_eval(env):
        return subprocess.run([MNV, "eval"], cwd=tmp_path, env=env, check=False, capture_output=True)

    result = run_eval(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout == b"utterance_hit@5: 0.95\nsegment_hit@3: 1.00\nmeeting_hit@1: 0.80\n"
    assert result.stderr == b""

    empty_cache = str(tmp_path / "empty-cache")
    failed = run_eval({**env, "HF_HOME": empty_cache, "HF_HUB_CACHE": empty_cache,
                       "HUGGINGFACE_HUB_CACHE": empty_cache})
    assert failed.returncode == 1
    assert failed.stdout == b""
    assert failed.stderr == b"mnv: error: Could not load minishlab/potion-base-8M. Check the model cache and retry.\n"
