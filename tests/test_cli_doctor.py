import os
from pathlib import Path

import pytest

from mnv import embeddings, mcp_server
from mnv.cli import main


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    for name in os.environ:
        if name.startswith("MNV_"):
            monkeypatch.delenv(name)
    Path("sample.txt").write_text("[00:00:01] Ada: Check the budget.\n")
    assert main(["ingest", "sample.txt", "--embedder", "hash"]) == 0

    def cached(name, *, role, local_files_only, quiet):
        assert name == "model2vec" and local_files_only and quiet
        return object()

    monkeypatch.setattr(embeddings, "get_embedder", cached)


def check(capsys, expected, *args):
    capsys.readouterr()
    try:
        code = main(["doctor", *args])
    except SystemExit as exc:
        code = exc.code
    output = capsys.readouterr()
    assert output.err == ""
    lines = iter(output.out.splitlines())
    for name, status in expected.items():
        assert next(lines) == f"{status} {name}"
        if status != "ok":
            assert next(lines).startswith("fix: ")
    assert list(lines) == []
    assert code == int("fail" in expected.values())
    return output.out


LOCAL = {
    "configuration": "ok",
    "data folder": "warn",
    "store": "ok",
    "cached weights": "ok",
    "MCP server": "ok",
}


def test_healthy_offline(capsys):
    check(capsys, LOCAL, "--offline")
    assert not Path(".mnv").exists()


def test_unknown_key(capsys):
    Path("mnv.yaml").write_text("models: {embed: {type: hash, typo: true}}")
    output = check(capsys, {"configuration": "fail"})
    assert "models.embed.typo" in output


def test_collections(capsys):
    Path("index").rename("custom")
    Path("custom/team").mkdir()
    Path("custom/layers.duckdb").rename("custom/team/layers.duckdb")
    Path("mnv.yaml").write_text("index_dir: custom\ncollections: {team: {}, other: {}}")
    check(capsys, {
        "configuration": "ok", "data folder": "warn", "store other": "fail",
        "store team": "ok", "cached weights": "ok", "MCP server": "fail",
    }, "--offline")


def test_missing_cache(capsys, monkeypatch):
    def missing(*args, **kwargs):
        raise embeddings.ModelLoadError("missing")

    monkeypatch.setattr(embeddings, "get_embedder", missing)
    Path(".mnv").mkdir()
    check(capsys, {**LOCAL, "data folder": "ok", "cached weights": "warn"}, "--offline")


@pytest.mark.parametrize("corrupt", [False, True])
def test_bad_store(capsys, corrupt):
    store = Path("index/layers.duckdb")
    if corrupt:
        store.write_bytes(b"broken")
    else:
        store.unlink()
    check(capsys, {**LOCAL, "store": "fail", "MCP server": "fail"}, "--offline")
    assert store.exists() == corrupt


def test_local_failures(capsys, monkeypatch):
    Path(".mnv").touch()

    def broken(*args, **kwargs):
        raise RuntimeError("private")

    monkeypatch.setattr(mcp_server, "create_server", broken)
    output = check(capsys, {**LOCAL, "data folder": "fail", "MCP server": "fail"}, "--offline")
    assert "private" not in output


@pytest.mark.parametrize("role", ["hash", "off", "openai"])
def test_no_local_weights(capsys, role, monkeypatch):
    monkeypatch.setattr(embeddings, "get_embedder", lambda *a, **kw: pytest.fail("loaded"))
    declaration = "off" if role == "off" else "{type: hash}"
    if role == "openai":
        declaration = "{type: openai, model: sample, base_url: 'http://127.0.0.1:1/v1'}"
    Path("mnv.yaml").write_text(f"models: {{embed: {declaration}}}")
    check(capsys, LOCAL, "--offline")
