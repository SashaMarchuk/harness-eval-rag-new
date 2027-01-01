"""Offline retrieval checks for EVAL-002 and EVAL-003."""

import json
import math
from contextlib import closing
from pathlib import Path

import pytest

from mnv import local_translation, role_chat, translation
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.find import Filters, find, open_find_store, store_ref

DATA = Path(__file__).resolve().parents[1] / "data"
TARGET = {"meeting_id": "2026-11-03-weekly-sync", "first": 4, "last": 4}
ROW = {"qid": "q1", "query": "How long is the verification link valid?", "relevant": [TARGET]}


@pytest.fixture
def gold(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "gold.jsonl"
    path.write_text(json.dumps(ROW) + "\n", encoding="utf-8")
    return path


def run(capsys, *options):
    code = main(["eval", "retrieval", "--gold", "gold.jsonl", *options])
    out, err = capsys.readouterr()
    assert (code, err) == (0, "")
    return json.loads(out) if "--json" in options else out


def test_retrieval_cli(gold, capsys):
    assert main(["ingest", str(DATA), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    report = run(capsys, "--json")
    ref = store_ref(Path("index"))
    hits = find([ref], ROW["query"], Filters(types=("window",)), 10, role=load_config().models["embed"])
    with closing(open_find_store(ref)) as conn:
        matching = {
            item_id for (item_id,) in conn.execute(
                """SELECT w.window_id FROM windows w
                   JOIN utterances u ON u.utterance_id = w.first_utterance
                   JOIN utterances v ON v.utterance_id = w.last_utterance
                   WHERE w.meeting_id = ? AND ? BETWEEN u.position AND v.position""",
                [TARGET["meeting_id"], TARGET["first"]],
            ).fetchall()
        }
    rank = next(i for i, hit in enumerate(hits, 1) if hit.item_id in matching)
    assert report["metrics"]["mrr@10"] == pytest.approx(1 / rank)
    assert report["metrics"]["recall@5"] == float(rank <= 5)
    assert report["metrics"]["ndcg@10"] == pytest.approx(1 / math.log2(rank + 1))


def test_retrieval_find_provider_parity(gold, capsys, monkeypatch, offline_network):
    question = "¿Cuándo será la próxima reunión?"
    translated = "When is the next meeting?"
    gold.write_text(json.dumps(ROW | {"query": question}) + "\n")
    Path("mnv.yaml").write_text(
        "language: {mode: english}\n"
        "models: {embed: {type: hash}, translate: {type: command, argv: [fake]}}\n"
    )
    Path("meeting.txt").write_text("The next meeting is on Monday morning.\n")
    calls, queries = [], []
    embed = HashEmbedder.embed_query

    def provider(config, role, messages, schema):
        assert config.models[role].provider == "command"
        calls.append((role, messages))
        return translated

    def spy(self, text):
        queries.append(text)
        return embed(self, text)

    monkeypatch.setattr(local_translation, "load_model", lambda: pytest.fail("unexpected local model"))
    monkeypatch.setattr(role_chat, "chat_role_json", provider)
    monkeypatch.setattr(HashEmbedder, "embed_query", spy)
    assert main(["ingest", "meeting.txt", "--store", "index"]) == 0
    capsys.readouterr()
    assert main(["find", question, "--store", "index", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["question"] == translated
    assert run(capsys, "--json")["translate_provider"] == "command"
    assert "translate_provider: command" in run(capsys)
    assert run(capsys, "--dry-run", "--json")["translate_provider"] == "command"
    assert calls == [("translate", translation.messages(question, "es"))] * 3
    assert queries == [translated] * 3


def test_long_turn_segments(gold, capsys):
    source = Path("long.txt")
    source.write_text(" ".join(f"w{n:04}" for n in range(1, 3201)) + "\n")
    assert main(["ingest", str(source), "--embedder", "hash"]) == 0
    capsys.readouterr()
    target = {"meeting_id": "long", "first": 1, "last": 1}
    gold.write_text(json.dumps(ROW | {"query": "w3200", "relevant": [target]}) + "\n")
    report = run(capsys, "--type", "segment", "--json")
    assert report["metrics"]["recall@5"] == 1


def test_eval_help(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["eval", "--help"])
    assert exit_info.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    for option in (
        "--config FILE", "--compare A.yaml B.yaml", "--collection NAME", "--type T",
        "--k K", "--limit N", "--replay DIR", "--record", "--json", "--dry-run",
    ):
        assert option in help_text


@pytest.mark.parametrize("bad", [
    b"{", b"\xff", b"null", b"[]", b"{}",
    *[json.dumps(ROW | {"extra": value}).encode() for value in (math.nan, math.inf, -math.inf)],
    *[json.dumps(ROW | fields).encode() for fields in (
        {"qid": None}, {"query": " "}, {"relevant": {}}, {"relevant": [None]},
        *[{"relevant": [TARGET | fields]} for fields in (
            {"meeting_id": ""}, {"first": True}, {"first": 0}, {"last": 3},
            {"last": 4.5}, {"grade": "high"}, {"grade": -1}, {"grade": False},
            {"grade": 10**320},
        )],
    )],
])
def test_invalid_third_line(gold, capsys, bad):
    gold.write_bytes(gold.read_bytes() * 2 + bad + b"\n")
    assert main(["eval", "retrieval", "--gold", str(gold)]) == 1
    out, err = capsys.readouterr()
    assert not out
    (line,) = err.splitlines()
    assert "line 3" in line


def test_config_hash(tmp_path, monkeypatch):
    from mnv.retrieval_eval import config_hash

    path = tmp_path / "settings.yaml"
    path.write_text(
        "index_dir: test\nmodels: {answer: {type: openai, base_url: local, "
        "model: example, api_key_env: KEY}}\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KEY", "synthetic-one")
    first = config_hash(load_config(path))
    assert len(bytes.fromhex(first)) == 32
    monkeypatch.setenv("KEY", "synthetic-two")
    path.write_text(
        "models: {answer: {api_key_env: KEY, model: example, base_url: local, "
        "type: openai}}\nindex_dir: test\n",
        encoding="utf-8",
    )
    assert config_hash(load_config(path)) == first
    path.write_text(path.read_text().replace("index_dir: test", "index_dir: other"))
    assert config_hash(load_config(path)) != first


def test_dry_run(gold, capsys, monkeypatch):
    from mnv import embeddings, find, providers, retrieval_eval

    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()

    def unexpected(*args, **kwargs):
        pytest.fail("dry run called search or a provider")

    monkeypatch.setattr(find, "find", unexpected)
    monkeypatch.setattr(retrieval_eval, "find", unexpected, raising=False)
    monkeypatch.setattr(embeddings.HashEmbedder, "embed_query", unexpected)
    monkeypatch.setattr(providers.OpenAIProvider, "chat", unexpected)
    gold.write_bytes(gold.read_bytes() * 3)
    result = run(capsys, "--dry-run", "--limit", "2", "--json")
    assert result["n"] == 2
    assert result["calls"] == {"embed": 2}
    text = run(capsys, "--dry-run").lower()
    assert "3" in text and "embed" in text


def test_dry_run_uses_stored_backend(gold, capsys):
    Path("settings.yaml").write_text(
        "models: {embed: {type: openai, base_url: local, model: example, api_key_env: KEY}}\n"
    )
    options = ("--dry-run", "--config", "settings.yaml", "--json")
    assert run(capsys, *options)["calls"] == {"embed": 2}
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    assert run(capsys, *options)["calls"] == {"embed": 1}


@pytest.mark.parametrize(("query", "calls"), [("abcdef", 1), ("abc def", 2)])
def test_dry_run_counts_only_submitted_queries(gold, capsys, query, calls):
    Path("settings.yaml").write_text(
        "models: {embed: {type: openai, base_url: local, model: example, "
        "api_key_env: KEY, max_input_chars: 4}}\n"
    )
    gold.write_text(json.dumps(ROW | {"query": query}) + "\n")
    report = run(capsys, "--dry-run", "--config", "settings.yaml", "--json")
    assert report["calls"] == {"embed": calls}


def test_store_override_changes_hash(gold, capsys):
    first = run(capsys, "--dry-run", "--json", "--store", "first")
    second = run(capsys, "--dry-run", "--json", "--store", "second")
    assert first["config_hash"] != second["config_hash"]


def test_short_credential_preserves_report(gold, capsys, monkeypatch):
    monkeypatch.setenv("KEY", "1")
    Path("settings.yaml").write_text(
        "models: {answer: {type: openai, base_url: local, model: example, api_key_env: KEY}}\n"
    )
    report = run(capsys, "--config", "settings.yaml", "--json", "--dry-run")
    assert report["n"] == 1
    assert report["calls"] == {"embed": 1}


def test_json_redacts_only_sensitive_id(gold, capsys, monkeypatch):
    monkeypatch.setenv("KEY", "synthetic-value")
    Path("settings.yaml").write_text(
        "models: {answer: {type: openai, base_url: local, model: example, api_key_env: KEY}}\n"
    )
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    gold.write_text(gold.read_text() + json.dumps(ROW | {"qid": "synthetic-value"}) + "\n")
    report = run(capsys, "--config", "settings.yaml", "--json")
    assert [row["qid"] for row in report["rows"]] == ["q1", "<redacted>"]


def test_config_options_and_formats(gold, capsys):
    config = Path("settings.yaml")
    config.write_text("index_dir: custom\nmodels: {embed: {type: hash}}\n", encoding="utf-8")
    assert main(["ingest", str(DATA), "--store", "custom", "--embedder", "hash"]) == 0
    capsys.readouterr()
    gold.write_text(json.dumps(ROW | {"qid": "запит"}, ensure_ascii=False) + "\n", encoding="utf-8")
    report = run(capsys, "--config", str(config), "--json")
    assert set(report) == {"stage", "config_hash", "n", "excluded", "metrics", "rows", "translate_provider"}
    assert report["translate_provider"] == "local"
    assert report["stage"] == "retrieval"
    assert report["n"] == 1
    assert report["rows"][0]["qid"] == "запит"
    assert report["rows"][0]["metrics"] == report["metrics"]
    assert set(report["metrics"]) == {"recall@5", "recall@10", "ndcg@5", "ndcg@10", "mrr@10"}
    assert report["excluded"] == dict.fromkeys(report["metrics"], 0)
    assert main(["--config", str(config), "eval", "retrieval", "--gold", str(gold), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == report
    text = run(capsys, "--config", str(config))
    for metric, value in report["metrics"].items():
        assert metric in text and f"{value:.2f}" in text


def test_collection(two_collections, capsys):
    ref = store_ref(load_config().index_dir / "finance")
    with closing(open_find_store(ref)) as conn:
        (meeting,) = conn.execute("SELECT meeting_id FROM meetings").fetchone()
    row = ROW | {"query": "budget", "relevant": [{"meeting_id": meeting, "first": 1, "last": 1}]}
    Path("gold.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    for name, expected in [("eng", 0), ("finance", 1)]:
        report = run(capsys, "--collection", name, "--json")
        assert report["metrics"]["recall@5"] == expected
    assert run(capsys, "--dry-run", "--json")["calls"] == {"embed": 2}
    assert run(capsys, "--dry-run", "--collection", "eng", "--json")["calls"] == {"embed": 1}


def test_rank_two():
    from mnv.retrieval_eval import score

    result = score([TARGET], [("other", 4, 4), (TARGET["meeting_id"], 4, 4)], [1, 5])
    assert result["mrr@10"] == 0.5
    assert result["recall@1"] == 0
    assert result["ndcg@5"] == pytest.approx(1 / math.log2(3))
    assert f"{result['ndcg@5']:.2f}" == "0.63"


def test_large_grades():
    from mnv.retrieval_eval import score

    ranges = [TARGET | {"grade": 1e308, "first": i, "last": i} for i in (1, 2)]
    result = score(ranges, [(TARGET["meeting_id"], 1, 1)], [5])
    assert result["ndcg@5"] == pytest.approx(1 / (1 + 1 / math.log2(3)))


def test_graded_overlap():
    from mnv.retrieval_eval import score

    ranges = [
        {"meeting_id": "m", "first": 1, "last": 2, "grade": 1},
        {"meeting_id": "m", "first": 3, "last": 5, "grade": 2},
        {"meeting_id": "m", "first": 7, "last": 9, "grade": 4},
        {"meeting_id": "m", "first": 10, "last": 11, "grade": 3},
    ]
    hits = [("m", 2, 3), ("m", 1, 5), ("other", 7, 11), ("m", 9, 9)]
    result = score(ranges, hits, [1, 3, 4])
    assert result["recall@1"] == result["recall@3"] == 0.5
    assert result["recall@4"] == 0.75
    assert result["ndcg@1"] == 0.5
    ideal = 4 + 3 / math.log2(3) + 2 / math.log2(4) + 1 / math.log2(5)
    assert result["ndcg@4"] == pytest.approx((2 + 4 / math.log2(5)) / ideal)


@pytest.mark.parametrize("rank, reciprocal", [(10, 0.1), (11, 0)])
def test_reciprocal_cutoff(rank, reciprocal):
    from mnv.retrieval_eval import score

    hits = [("other", 1, 4)] * (rank - 1) + [(TARGET["meeting_id"], 1, 4)]
    result = score([TARGET], hits, [11])
    assert result["mrr@10"] == reciprocal
    assert result["recall@11"] == 1


def test_metric_exclusions():
    from mnv.retrieval_eval import aggregate, score

    undefined = score([], [], [5])
    missed = score([TARGET], [], [5])
    hit = score([TARGET], [(TARGET["meeting_id"], 4, 4)], [5])
    assert aggregate([undefined]) == (dict.fromkeys(hit), dict.fromkeys(hit, 1))
    assert aggregate([undefined, missed, hit]) == (dict.fromkeys(hit, 0.5), dict.fromkeys(hit, 1))


def test_exclusions_in_report(gold, capsys):
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    empty = json.dumps(ROW | {"qid": "empty", "relevant": []}) + "\n"
    gold.write_text(empty + gold.read_text(), encoding="utf-8")
    report = run(capsys, "--json", "--limit", "1")
    assert report["n"] == 1
    assert report["metrics"] == dict.fromkeys(report["excluded"])
    assert report["excluded"] == dict.fromkeys(report["metrics"], 1)
    report = run(capsys, "--json")
    assert report["n"] == 2
    assert report["excluded"] == dict.fromkeys(report["metrics"], 1)
    assert report["metrics"] == report["rows"][1]["metrics"]


def test_rechunk_and_types(gold, capsys):
    original = gold.read_bytes()
    for options in ([], ["--config", "small.yaml"]):
        Path("small.yaml").write_text("layers: {window_max_tokens: 100}\n", encoding="utf-8")
        assert main([*options, "ingest", str(DATA), "--embedder", "hash"]) == 0
        capsys.readouterr()
        report = run(capsys, *options, "--json", "--k", "1", "7")
        assert set(report["metrics"]) == {"recall@1", "recall@7", "ndcg@1", "ndcg@7", "mrr@10"}
        assert report["metrics"]["recall@7"] == 1
        assert gold.read_bytes() == original
    for kind in ("utterance", "segment", "meeting"):
        report = run(capsys, "--json", "--type", kind, "--k", "10")
        assert report["metrics"]["recall@10"] == 1
