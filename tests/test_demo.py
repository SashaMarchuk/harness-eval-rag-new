import socket
import subprocess
import tempfile
from importlib.resources import files
from pathlib import Path
from zipfile import ZipFile

import pytest

from mnv import cli, demo
from mnv.embeddings import HashEmbedder, ModelLoadError
from mnv.ingest import read_transcript
from mnv.search import SearchError


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected network or configuration access")

    def missing(name, *, quiet, local_files_only):
        assert (name, quiet, local_files_only) == ("model2vec", True, True)
        raise ModelLoadError("empty cache")

    from mnv import local_translation

    monkeypatch.setattr(local_translation, "load_model", forbidden)
    monkeypatch.setattr(demo, "get_embedder", missing)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("HF_HOME", str(tmp_path / "cache"))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(cli, "load_config", forbidden)
    return tmp_path


CITATION = "Launch review | Maya | 01:15"
EVIDENCE = "The launch date is June 18. We will publish the release notes that morning."
NEXT = [
    "mnv ingest data",
    'mnv find "billing"',
    "mnv serve",
]


def test_fresh_machine(isolated, capsys, monkeypatch):
    score = demo.search

    def check_workspace(index, query, limit):
        workspace, = isolated.iterdir()
        assert [p.name for p in workspace.iterdir()] == ["meetings"]
        return score(index, query, limit)

    monkeypatch.setattr(demo, "search", check_workspace)
    assert cli.main(["demo"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert output.out.count("keyword search only") == 1
    assert CITATION in output.out
    assert EVIDENCE in output.out
    assert output.out.splitlines()[-3:] == NEXT
    assert not list(isolated.iterdir())


def test_cleanup_on_failure(isolated, monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise SearchError("search failed")

    monkeypatch.setattr(demo, "search", fail)
    assert cli.main(["demo"]) == 1
    assert capsys.readouterr().err.startswith("mnv: error:")
    assert not list(isolated.iterdir())


@pytest.mark.parametrize("arguments", [[], ["--download"]])
def test_hybrid(isolated, capsys, monkeypatch, arguments):
    loads = []
    ranked = []

    def load(name, *, quiet, local_files_only):
        loads.append((name, quiet, local_files_only))
        return HashEmbedder()

    def record(hits, limit):
        results = merge(hits, limit)
        ranked.extend(results)
        return results

    merge = demo.merge_hits
    monkeypatch.setattr(demo, "get_embedder", load)
    monkeypatch.setattr(demo, "merge_hits", record)
    assert cli.main(["demo", *arguments]) == 0
    assert loads == [("model2vec", True, not arguments)]
    assert ranked[0].keyword_matched
    assert ranked[0].vector_score > 0
    assert ranked[0].fused > 1 / 61
    output = capsys.readouterr()
    assert output.err == ""
    assert "keyword search only" not in output.out
    assert CITATION in output.out
    assert EVIDENCE in output.out
    assert output.out.splitlines()[-3:] == NEXT
    assert not list(isolated.iterdir())


def test_package(tmp_path):
    samples = files("mnv").joinpath("demo_data")
    expected = {
        "Launch review.txt": ("Maya", 75),
        "Support sync.vtt": ("Omar", 32),
        "Design review.txt": ("Lin", 125),
    }
    for name, citation in expected.items():
        utterance = read_transcript(samples.joinpath(name)).utterances[0]
        assert (utterance.speaker, utterance.start_seconds) == citation
    assert "synthetic" in samples.joinpath("README.md").read_text()
    subprocess.run(
        ["uv", "build", "--offline", "--wheel", "--out-dir", str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], check=True,
    )
    with ZipFile(next(tmp_path.glob("*.whl"))) as wheel:
        for name in [*expected, "README.md"]:
            assert wheel.read(f"mnv/demo_data/{name}") == samples.joinpath(name).read_bytes()


@pytest.mark.parametrize("hybrid", [False, True])
def test_demo_markdown_sample(isolated, monkeypatch, capsys, hybrid):
    samples = isolated / "demo_data"
    samples.mkdir()
    sample = samples / "Notes.md"
    sample.write_text("# Planning\nAna: The launch date is June 18.\n")
    monkeypatch.setattr(demo, "files", lambda _: isolated)
    monkeypatch.setattr(demo, "SAMPLES", (sample.name,))
    if hybrid:
        monkeypatch.setattr(demo, "get_embedder", lambda *args, **kwargs: HashEmbedder())
    assert cli.main(["demo"]) == 0
    assert "The launch date is June 18." in capsys.readouterr().out
