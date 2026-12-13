"""The `data_dir` and `sources` configuration keys (SRC-001, CFG-001, CFG-003).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
and openspec/changes/add-providers-and-readers/specs/providers/spec.md
"""

import os
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.config import ConfigError, load_config


def _write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _sync(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["sync", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _clear_mnv_environment(monkeypatch) -> None:
    for name in list(os.environ):
        if name.startswith("MNV_"):
            monkeypatch.delenv(name)


def test_source_path_override_reaches_sync(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    _write_config(tmp_path, "sources: {team: {type: folder, path: src}}")
    (tmp_path / "src").mkdir()
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "Weekly Sync.txt").write_text("Ann: hello\n", encoding="utf-8")
    monkeypatch.setenv("MNV_SOURCES__TEAM__PATH", "other")

    code, out, err = _sync(capsys)

    assert code == 0, err
    assert out == ["new\tteam\tWeekly Sync.txt\tweekly-sync"]
    assert err == []


def test_data_dir_override_moves_the_manifest(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    _write_config(tmp_path, "sources: {team: {type: folder, path: src}}")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.txt").write_text("Ann: hello\n", encoding="utf-8")
    monkeypatch.setenv("MNV_DATA_DIR", "store")

    code, out, err = _sync(capsys)

    assert code == 0, err
    assert out == ["new\tteam\ta.txt\ta"]
    assert (tmp_path / "store" / "manifest.sqlite").is_file()
    assert not (tmp_path / ".mnv").exists()


def test_override_creates_an_undeclared_source(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(
        environ={"MNV_SOURCES__NOTES__TYPE": "folder", "MNV_SOURCES__NOTES__PATH": "notes"}
    )

    assert config.sources["notes"].type == "folder"
    assert config.sources["notes"].path == "notes"
    config.validate_sources()


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("MNV_SOURCES__TEAM__PTH", "other", "unknown key sources.team.pth"),
        (
            "MNV_SOURCES__TEAM__SUFFIXES",
            ".txt",
            "sources.team.suffixes does not accept a scalar override",
        ),
        ("MNV_SOURCES__TEAM", "other", "sources.team does not accept a scalar override"),
        ("MNV_SOURCES", "other", "sources does not accept a scalar override"),
        ("MNV_SOURCES__BAD.NAME__PATH", "other", "invalid source name sources.bad.name"),
        ("MNV_SOURCES__TEAM__PATH", "''", "sources.team.path has an invalid value"),
        ("MNV_SOURCES__TEAM__PATH", "[other]", "sources.team.path must be a YAML scalar"),
        ("MNV_SOURCES__TEAM__TYPE", "s3", "sources.team.type has an invalid type"),
        ("MNV_SOURCES__TEAM__PATH__X", "other", "unknown key sources.team.path.x"),
        ("MNV_DATA_DIR", "", "data_dir has an invalid value"),
        ("MNV_DATA_DIR", "5", "data_dir has an invalid value"),
        ("MNV_DATA_DIR__X", "store", "unknown key data_dir.x"),
    ],
)
def test_invalid_source_override_names_the_key(tmp_path, name, value, message):
    path = _write_config(tmp_path, "sources: {team: {type: folder, path: src}}")

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={name: value})

    assert str(error.value) == message
    assert len(str(error.value).splitlines()) == 1
