"""Offline checks for querying stores with different pinned encoders."""

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pytest
from fastapi.testclient import TestClient
from test_http_server import call, initialize

from mnv import mcp_query, store
from mnv.cli import main
from mnv.config import SearchSettings, load_config
from mnv.embeddings import Model2VecEmbedder, MultilingualEmbedder
from mnv.find import Filters, FindHit, Ranked, combine, find, resolve_stores
from mnv.http_server import create_app
from mnv.store import STORE_FILE


@pytest.fixture
def mixed(two_collections, monkeypatch):
    calls = []

    class FakeModel:
        dim = 256

        def __init__(self, name):
            self.name = name

        def encode(self, texts):
            calls.append(self.name)
            return np.ones((len(texts), self.dim))

    def snapshot(*, repo_id, revision, **options):
        assert (repo_id, revision) in {
            (cls.model_id, cls.revision) for cls in (Model2VecEmbedder, MultilingualEmbedder)
        }
        if repo_id == MultilingualEmbedder.model_id:
            assert options["local_files_only"]
        return repo_id

    monkeypatch.setattr("huggingface_hub.snapshot_download", snapshot)
    monkeypatch.setattr("model2vec.StaticModel.from_pretrained", lambda path, **kw: FakeModel(path))
    monkeypatch.delenv("MNV_EMBEDDER")
    for collection, cls in (("eng", Model2VecEmbedder), ("finance", MultilingualEmbedder)):
        with duckdb.connect(str(Path("index") / collection / STORE_FILE)) as db:
            db.execute("UPDATE store_info SET value=? WHERE key='embedder'", [cls.name])
    return calls


@pytest.mark.parametrize("explicit", [False, True])
def test_find_uses_each_store_identity(mixed, explicit, capsys):
    if explicit:
        with Path("mnv.yaml").open("a") as file:
            file.write("\nmodels: {embed: {type: hash}}\n")
    assert main(["find", "budget", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)
    assert set(mixed) == {Model2VecEmbedder.model_id, MultilingualEmbedder.model_id}


@pytest.mark.parametrize("command", ["ingest", "build"])
def test_explicit_mismatch_preserves_store_bytes(mixed, capsys, command):
    with Path("mnv.yaml").open("a") as file:
        file.write("\nmodels: {embed: {type: hash}}\n")
    paths = list(Path("index").glob("*/layers.duckdb"))
    before = [path.read_bytes() for path in paths]
    args = [command]
    if command == "ingest":
        args += ["meetings/eng", "--store", "index/eng"]
    assert main(args) == 1
    (line,) = capsys.readouterr().err.splitlines()
    assert Model2VecEmbedder.name in line and "hash-256-v1" in line
    assert line.endswith("run mnv rebuild " + ("--store index/eng" if command == "ingest" else "--collection eng"))
    assert [path.read_bytes() for path in paths] == before
    assert mixed == []


@pytest.mark.parametrize("command", ["ingest", "build"])
@pytest.mark.parametrize("remote", [False, True])
def test_remote_mismatch_names_rebuild_command(mixed, capsys, command, remote, openai_transport):
    provider = openai_transport()
    database = Path("index/eng") / STORE_FILE
    previous = Model2VecEmbedder.name
    if remote:
        previous = "openai:previous:256"
        with duckdb.connect(str(database)) as db:
            db.execute("UPDATE store_info SET value=? WHERE key='embedder'", [previous])
    before = database.read_bytes()
    with Path("mnv.yaml").open("a") as file:
        file.write("\nmodels: {embed: {type: openai, model: other, base_url: https://embed.example.test/v1}}\n")
    args = [command]
    if command == "ingest":
        args += ["meetings/eng", "--store", "index/eng"]
    assert main(args) == 1
    (line,) = capsys.readouterr().err.splitlines()
    assert previous in line and "openai:other" in line
    assert line.endswith("run mnv rebuild " + ("--store index/eng" if command == "ingest" else "--collection eng"))
    assert provider.requests == []
    assert database.read_bytes() == before


def test_query_by_store(mixed):
    for collection, cls in (("eng", Model2VecEmbedder), ("finance", MultilingualEmbedder)):
        with duckdb.connect(str(Path("index") / collection / STORE_FILE), read_only=True) as db:
            dimension, embed = mcp_query.make_query_embedder(db)
            assert len(embed("budget")) == dimension
            assert mixed[-1] == cls.model_id


@pytest.mark.parametrize(("cached", "size"), [(False, 100), (False, 101), (False, 512), (True, 512)])
def test_new_store_notice_before_download(mixed, monkeypatch, capsys, cached, size):
    import huggingface_hub

    monkeypatch.delenv("HF_HUB_OFFLINE")
    monkeypatch.setattr(MultilingualEmbedder, "weights_mb", size)
    monkeypatch.setattr(
        huggingface_hub, "try_to_load_from_cache", lambda *args, **kw: "cached" if cached else None
    )
    snapshot = huggingface_hub.snapshot_download
    capsys.readouterr()

    def check_notice(**kwargs):
        assert kwargs["local_files_only"] is cached
        lines = capsys.readouterr().err.splitlines()
        notice = f"Downloading minishlab/potion-multilingual-128M ({size} MB of weights)."
        assert lines == ([] if cached or size <= 100 else [notice])
        return snapshot(**{**kwargs, "local_files_only": True})

    monkeypatch.setattr(huggingface_hub, "snapshot_download", check_notice)
    store.ingest(Path("meetings/eng"), Path("new"), "model2vec-multilingual")
    assert set(mixed) == {MultilingualEmbedder.model_id}
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("command", ["ingest", "build"])
def test_existing_multilingual_store_requires_cached_weights(mixed, monkeypatch, capsys, command):
    monkeypatch.delenv("HF_HUB_OFFLINE")
    monkeypatch.setattr("huggingface_hub.try_to_load_from_cache", lambda *a, **kw: None)
    attempts = []

    def missing(**kwargs):
        attempts.append(kwargs["local_files_only"])
        raise FileNotFoundError

    monkeypatch.setattr("huggingface_hub.snapshot_download", missing)
    source = next(Path("meetings/finance").glob("*.txt"))
    source.write_text(source.read_text() + "\nAda: New budget detail.\n")
    database = Path("index/finance") / STORE_FILE
    before = database.read_bytes()
    if command == "build":
        assert main(["sync"]) == 0
        args = ["build"]
    else:
        args = ["ingest", str(source), "--store", "index/finance"]
    assert main(args) == 1
    assert attempts == [True]
    assert "Downloading" not in capsys.readouterr().err
    assert database.read_bytes() == before


def test_mixed_build_shares_download_for_new_store(mixed, monkeypatch, capsys):
    monkeypatch.delenv("HF_HUB_OFFLINE")
    monkeypatch.setattr("huggingface_hub.try_to_load_from_cache", lambda *a, **kw: None)
    import huggingface_hub

    snapshot = huggingface_hub.snapshot_download
    attempts = []

    def download(**kwargs):
        attempts.append(kwargs["local_files_only"])
        return snapshot(**{**kwargs, "local_files_only": True})

    monkeypatch.setattr("huggingface_hub.snapshot_download", download)
    config = Path("mnv.yaml")
    config.write_text(config.read_text().replace("  finance: {}", "  finance: {}\n  sales: {}")
                      + '    - folder: "sales/"\n      collection: sales\n')
    Path("meetings/sales").mkdir()
    Path("meetings/sales/2026-01-15 sales.txt").write_text("Ada: Sales grew this quarter.\n")
    source = next(Path("meetings/finance").glob("*.txt"))
    source.write_text(source.read_text() + "\nAda: New budget detail.\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert attempts == [False]
    assert capsys.readouterr().err.count("Downloading") == 1
    assert (Path("index/sales") / STORE_FILE).exists()


@pytest.mark.parametrize("command", ["ingest", "build"])
def test_internal_alias_cannot_select_multilingual_weights_in_english(mixed, monkeypatch, capsys, command):
    config = Path("mnv.yaml")
    config.write_text(config.read_text().replace("multilingual", "english") + "index_dir: fresh\n")
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec-multilingual")
    monkeypatch.delenv("HF_HUB_OFFLINE")
    monkeypatch.setattr("huggingface_hub.try_to_load_from_cache", lambda *a, **kw: None)
    monkeypatch.setattr("huggingface_hub.snapshot_download", lambda **kw: pytest.fail("model loaded"))
    args = ["ingest", "meetings/eng", "--store", "fresh"] if command == "ingest" else ["build"]
    assert main(args) == 1
    assert "Unknown embedder: 'model2vec-multilingual'" in capsys.readouterr().err
    assert not list(Path("fresh").rglob(STORE_FILE))


def test_implicit_writes_preserve_existing_models(mixed, capsys):
    for collection in ("eng", "finance"):
        # The store knows a built file by its path, so only new text loads a model.
        source = next(Path("meetings", collection).glob("*.txt"))
        source.write_text(source.read_text() + "\nAda: One more remark.\n")
        assert main(["ingest", f"meetings/{collection}", "--store", f"index/{collection}"]) == 0
    assert set(mixed) == {Model2VecEmbedder.model_id, MultilingualEmbedder.model_id}
    mixed.clear()
    for collection in ("eng", "finance"):
        source = next(Path("meetings", collection).glob("*.txt"))
        source.write_text(source.read_text() + "\nAda: New budget detail.\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert set(mixed) == {Model2VecEmbedder.model_id, MultilingualEmbedder.model_id}
    for collection, cls in (("eng", Model2VecEmbedder), ("finance", MultilingualEmbedder)):
        with duckdb.connect(str(Path("index") / collection / STORE_FILE), read_only=True) as db:
            assert db.execute("SELECT value FROM store_info WHERE key='embedder'").fetchone() == (cls.name,)
    assert capsys.readouterr().err == ""


def test_new_multilingual_store_uses_selected_model(mixed, capsys):
    assert main(["ingest", "meetings/eng", "--store", "new"]) == 0
    assert set(mixed) == {MultilingualEmbedder.model_id}
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("missing", [Model2VecEmbedder, MultilingualEmbedder])
@pytest.mark.parametrize("selector", ["implicit", "hash", "off", "model2vec", "env"])
def test_doctor_checks_each_stored_model_in_one_mode(mixed, monkeypatch, capsys, missing, selector):
    from mnv import embeddings

    if selector == "env":
        monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    elif selector != "implicit":
        embed = "off" if selector == "off" else f"{{type: {selector}}}"
        with Path("mnv.yaml").open("a") as file:
            file.write(f"\nmodels: {{embed: {embed}}}\n")

    checked = []

    def cache(name, *, role, local_files_only, quiet):
        assert local_files_only and quiet
        _, backend = embeddings.select_embedder(name, role=role)
        checked.append(backend)
        if backend is missing:
            raise embeddings.ModelLoadError("missing")

    monkeypatch.setattr(embeddings, "get_embedder", cache)
    assert main(["doctor", "--offline"]) == 0
    assert sorted(model.model_id for model in checked) == [
        Model2VecEmbedder.model_id, MultilingualEmbedder.model_id,
    ]
    lines = capsys.readouterr().out.splitlines()
    for model in checked:
        status = "warn" if model is missing else "ok"
        assert f"{status} cached weights {model.model_id}" in lines


@pytest.mark.parametrize("cached", [True, False])
@pytest.mark.parametrize("inferred", [True, False])
def test_multilingual_doctor(mixed, monkeypatch, cached, capsys, inferred):
    from mnv import embeddings

    if inferred:
        Path("mnv.yaml").write_text("collections: {eng: {}, finance: {}}\n")
        with duckdb.connect(str(Path("index") / "eng" / STORE_FILE)) as db:
            db.execute("UPDATE store_info SET value='english' WHERE key='language.mode'")
    if not cached:
        def missing(**kwargs):
            assert kwargs["local_files_only"]
            raise FileNotFoundError

        monkeypatch.setattr("huggingface_hub.snapshot_download", missing)
    main(["doctor", "--offline"])
    status = "ok" if cached else "warn"
    lines = capsys.readouterr().out.splitlines()
    expected = [f"{status} cached weights {embeddings.MultilingualEmbedder.model_id}"]
    expected.insert(0, f"{status} cached weights {embeddings.Model2VecEmbedder.model_id}")
    assert [line for line in lines if "cached weights" in line] == expected


def test_ask_uses_both_stores(mixed, capsys):
    script = Path("reply.py")
    script.write_text("import sys\nprint(sys.argv[1])\n")
    reply = json.dumps({"claims": [{"text": "Budget update", "citations": []}]})
    argv = json.dumps([sys.executable, str(script.resolve()), reply])
    with Path("mnv.yaml").open("a") as file:
        file.write(f"\nmodels: {{embed: {{type: hash}}, answer: {{type: command, argv: {argv}}}}}\n")
    assert main(["ask", "budget", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["claims"]
    assert set(mixed) == {Model2VecEmbedder.model_id, MultilingualEmbedder.model_id}


def test_http_mixed_search(mixed, capsys):
    assert main(["users", "add", "alex", "--admin"]) == 0
    assert main(["keys", "create", "--user", "alex"]) == 0
    key = capsys.readouterr().out.strip()
    with TestClient(create_app(load_config()), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        result = call(client, headers, "search", query="budget")
        assert result["results"]
    assert set(mixed) == {Model2VecEmbedder.model_id, MultilingualEmbedder.model_id}


def test_joint_vector_scaling():
    rows = []
    for collection, score in (("eng", 0.2), ("eng", 0.4), ("finance", 0.8)):
        hit = FindHit(collection, "window", str(score), 0, score, False, "m", "", None, None, (), "")
        rows.append(Ranked(hit, 0, score, False, False, True))
    hits = combine(rows, SearchSettings(), 3)
    assert [hit.fused for hit in hits] == pytest.approx([0.5, 1 / 6, 0])


def test_different_dimensions(tmp_path, monkeypatch):
    from mnv import embeddings, semantic

    class ShortHash(embeddings.HashEmbedder):
        name = "short-test"
        dimension = 64

        def __init__(self, *, quiet=False):
            pass

    source = tmp_path / "sample.txt"
    source.write_text("2026-11-03\nTitle\nAda: budget update\n")
    store.ingest(source, tmp_path / "a", "hash")
    monkeypatch.setattr(embeddings, "MultilingualEmbedder", ShortHash)
    monkeypatch.setitem(semantic._BACKENDS, ShortHash.name, "model2vec-multilingual")
    store.ingest(source, tmp_path / "b", "model2vec-multilingual")
    config = load_config()
    stores = [resolve_stores(config, store=tmp_path / name)[0] for name in ("a", "b")]
    hits = find(stores, "budget", Filters(), 10, role=None)
    assert {hit.collection for hit in hits} == {ref.collection for ref in stores}
