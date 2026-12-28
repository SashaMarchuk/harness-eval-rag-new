import json
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))
import translation
import translation_data as data


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("live benchmark operation during replay")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(translation, "load_model", forbidden)
    monkeypatch.setattr(data, "urlopen", forbidden)


def replay(output, *, inputs=None, responses=None):
    candidate = {
        "id": "sample",
        "model": "demo/sample",
        "revision": "a" * 40,
        "license": "MIT",
        "files": {"weights": {"bytes": 100}, "config": {"bytes": 3}},
    }
    rows = {lang: ["one two"] for lang in data.LANGUAGES} | {"en": ["one two"]}
    cases = [{"language": "es", "text": "Ana Ana 24", "protected": ["Ana", "Ana", "24"]}]
    times = iter([5.0, 7.0])
    translated = responses if responses is not None else ["one two"]
    return translation.run_candidate(
        candidate,
        rows if inputs is None else inputs,
        cases,
        {"cases": "abc"},
        lambda lang, texts: ["Ana Anna 240"] if texts == ["Ana Ana 24"] else translated,
        lambda hypotheses, references: 100.0 if hypotheses == references else 0.0,
        lambda: next(times),
        output,
        metric="mock-chrf",
        runtime={"device": "cpu"},
    )


def test_replay_run(tmp_path):
    result = replay(tmp_path)
    assert json.loads((tmp_path / "sample.json").read_text()) == result
    assert result["scores"] == dict.fromkeys(data.LANGUAGES, 100.0)
    assert result["kept"] == 1
    assert result["total"] == 3
    assert result["words"] == 8
    assert result["elapsed_seconds"] == 2.0
    assert result["seconds_per_1000_words"] == 250.0
    assert result["download_bytes"] == 103
    assert result["metric"] == "mock-chrf"
    assert result["inputs"] == {"cases": "abc"}
    assert result["command"].endswith("--candidate sample")


@pytest.mark.parametrize(
    "output,expected",
    [
        ("Ana Ana 24.", 3),
        ("ana ANA 24", 1),
        ("Anabel 124", 0),
        ("Ana, 24", 2),
        ("Ana Ana Ana 24", 3),
    ],
)
def test_exact_occurrences(output, expected):
    assert translation.count_kept(output, ["Ana", "Ana", "24"]) == expected


@pytest.mark.parametrize(
    "rows",
    [
        {},
        {key: [] for key in ("es", "fr", "de", "uk", "en")},
        {key: [" "] for key in ("es", "fr", "de", "uk", "en")},
        {key: ["a"] for key in ("es", "fr", "de", "uk", "en")} | {"en": ["a", "b"]},
    ],
)
def test_invalid_rows(tmp_path, rows):
    with pytest.raises(ValueError):
        replay(tmp_path, inputs=rows)


def test_incomplete_output(tmp_path):
    with pytest.raises(ValueError):
        replay(tmp_path, responses=[])
    assert not list(tmp_path.iterdir())


def test_inputs_changed_byte(tmp_path):
    import hashlib

    path = tmp_path / "sample"
    path.write_bytes(b"bad")
    file = {
        "bytes": 3,
        "sha256": hashlib.sha256(b"abc").hexdigest(),
        "url": "https://huggingface.co/example",
    }
    with pytest.raises(ValueError, match="checksum"):
        data.verify_file(path, file)


def test_inputs_missing_row():
    rows = dict.fromkeys((*data.LANGUAGES, "en"), ["text"] * 1011)
    with pytest.raises(ValueError, match="1012"):
        data.validate_flores(rows)


@pytest.mark.parametrize("filename", ["../weights", "/weights", "sub/file", "..", "a\\b"])
def test_inputs_unsafe_path(tmp_path, filename):
    with pytest.raises(ValueError, match="filename"):
        data.safe_path(tmp_path, filename)


def test_inputs_invalid_manifest():
    manifest = json.loads(data.MANIFEST.read_text())
    data.validate_manifest(manifest)
    models = manifest["candidates"]
    with pytest.raises(ValueError, match="duplicate"):
        data.validate_manifest(manifest | {"candidates": models + [models[0]]})
    for field, value in [("revision", "main"), ("license", "CC-BY-NC-4.0")]:
        changed = [models[0] | {field: value}, *models[1:]]
        with pytest.raises(ValueError, match=field):
            data.validate_manifest(manifest | {"candidates": changed})


def test_inputs_wrong_repository():
    manifest = json.loads(data.MANIFEST.read_text())
    manifest["candidates"][0]["model"] = "other/model"
    with pytest.raises(ValueError, match="file URL"):
        data.validate_manifest(manifest)


def test_worker_path_survives_directory_change(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    command = translation.worker_command("sample", Path("staging"))
    assert Path(command[-1]) == tmp_path / "staging"


def test_dispatch_incomplete(tmp_path):
    destination = tmp_path / "results"
    models = [{"id": "sample"}]
    with pytest.raises(ValueError, match="incomplete"):
        translation.dispatch(models, destination, lambda command: None)
    assert not destination.exists()


def test_dispatch_success(tmp_path):
    destination = tmp_path / "results"
    models = [{"id": "sample"}]
    commands = []

    def worker(command):
        commands.append(command)
        replay(Path(command[-1]))

    translation.dispatch(models, destination, worker)
    assert list(destination.iterdir()) == [destination / "sample.json"]
    command = commands[0]
    assert command[:2] == ["uv", "run"]
    assert "--with" in command
    assert command[-4:-1] == ["--worker", "sample", "--output-dir"]
    assert Path(command[-1]) != destination


def test_dispatch_failure(tmp_path):
    destination = tmp_path / "results"
    models = [{"id": "sample"}, {"id": "second"}]
    destination.mkdir()
    original = destination / "sample.json"
    original.write_text("old")

    def worker(command):
        if command[-3] == "second":
            raise RuntimeError("worker failed")
        replay(Path(command[-1]))

    with pytest.raises(RuntimeError, match="worker failed"):
        translation.dispatch(models, destination, worker)
    assert original.read_text() == "old"


def test_dispatch_stale_file(tmp_path):
    (tmp_path / "unknown.json").write_text("{}")
    with pytest.raises(ValueError, match="stale"):
        translation.dispatch([{"id": "sample"}], tmp_path, lambda command: None)


@pytest.mark.parametrize("symlink", [False, True])
def test_dispatch_rejects_invalid_destination_before_replay(tmp_path, symlink):
    original = tmp_path / "sample.json"
    original.write_text("old")
    conflict = tmp_path / "second.json"
    if symlink:
        conflict.symlink_to(original)
    else:
        conflict.mkdir()

    def worker(command):
        pytest.fail("worker started despite invalid destination")

    with pytest.raises(ValueError, match="invalid result file"):
        translation.dispatch([{"id": "sample"}, {"id": "second"}], tmp_path, worker)
    assert original.read_text() == "old"
