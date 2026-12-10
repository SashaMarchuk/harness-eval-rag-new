import subprocess
import sys
from pathlib import Path


def _check(cwd: Path, *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), *options, "config", "check"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_config_check_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    result = _check(tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: model2vec",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
    ]


def test_config_check_explicit_hash(tmp_path):
    (tmp_path / "selected.yaml").write_text("models: {embed: {type: hash}}", encoding="utf-8")
    result = _check(tmp_path, "--config", "selected.yaml")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: hash",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
    ]


def test_config_check_lookup_order(tmp_path, monkeypatch):
    (tmp_path / "mnv.yaml").write_text("models: {embed: {type: model2vec}}", encoding="utf-8")
    (tmp_path / "other.yaml").write_text("models: {embed: {type: hash}}", encoding="utf-8")
    (tmp_path / "explicit.yaml").write_text("models: {embed: off}", encoding="utf-8")
    monkeypatch.setenv("MNV_CONFIG", "other.yaml")

    selected = _check(tmp_path)
    assert selected.returncode == 0, selected.stderr
    assert selected.stdout.splitlines()[0] == "embed: hash"

    explicit = _check(tmp_path, "--config", "explicit.yaml")
    assert explicit.returncode == 0, explicit.stderr
    assert explicit.stdout.splitlines()[0] == "embed: off"

    missing = _check(tmp_path, "--config", "missing.yaml")
    assert missing.returncode == 1
    assert missing.stdout == ""
    assert missing.stderr.splitlines() == ["mnv: error: cannot read configuration file"]

    monkeypatch.delenv("MNV_CONFIG")
    fallback = _check(tmp_path)
    assert fallback.returncode == 0, fallback.stderr
    assert fallback.stdout.splitlines()[0] == "embed: model2vec"


def test_config_check_diagnostic_uses_path_without_value(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {summarize: {type: openai, timout_s: synthetic-secret}}", encoding="utf-8"
    )
    result = _check(tmp_path)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key models.summarize.timout_s"]
