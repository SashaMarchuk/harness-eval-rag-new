"""The `data_dir` and `sources` configuration keys (SRC-001, CFG-001, CFG-003).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
and openspec/changes/add-providers-and-readers/specs/providers/spec.md
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.config import DEFAULT_SUFFIXES, ConfigError, load_config
from mnv.ingest import READERS

# Hand-written parse summary of one `Name: text` line (SRC-009).
SPEAKER_ONE = "reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1"
FORMAT_ERROR = (
    "mnv: error: sources.team.format has an invalid value: expected one of"
    " docx, whisper, webvtt, srt, speaker-lines, paragraphs. Check mnv.yaml and retry."
)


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
        if name.startswith("MNV_") and name != "MNV_HOME":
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
    assert out == [
        "new\tteam\tWeekly Sync.txt\tweekly-sync",
        f"parsed\tteam\tWeekly Sync.txt\t{SPEAKER_ONE}",
    ]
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
    assert out == ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"]
    assert (tmp_path / "store" / "manifest.sqlite").is_file()
    assert not (tmp_path / ".mnv").exists()


@pytest.mark.parametrize("value", ["nope", "SRT"])
def test_config_check_rejects_an_unknown_source_format(tmp_path, monkeypatch, capsys, value):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    _write_config(tmp_path, f"sources: {{team: {{type: folder, path: src, format: {value}}}}}")

    code = main(["config", "check"])

    assert code == 1
    assert capsys.readouterr().err.splitlines() == [FORMAT_ERROR]


@pytest.mark.parametrize("reader", READERS)
def test_source_format_accepts_every_reader_name(tmp_path, reader):
    path = _write_config(
        tmp_path, f"sources: {{team: {{type: folder, path: src, format: {reader}}}}}"
    )

    config = load_config(path, environ={})

    config.validate_sources()
    assert config.sources["team"].format == reader


def test_unknown_source_format_override_stops_sync_before_reading(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    _write_config(tmp_path, "sources: {team: {type: folder, path: src}}")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.txt").write_text("Ann: hello\n", encoding="utf-8")
    monkeypatch.setenv("MNV_SOURCES__TEAM__FORMAT", "nope")

    assert _sync(capsys) == (1, [], [FORMAT_ERROR])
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
        (
            "MNV_SOURCES__TEAM__FOLDER_IDS",
            "root",
            "sources.team.folder_ids does not accept a scalar override",
        ),
    ],
)
def test_invalid_source_override_names_the_key(tmp_path, name, value, message):
    path = _write_config(tmp_path, "sources: {team: {type: folder, path: src}}")

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={name: value})

    assert str(error.value) == message
    assert len(str(error.value).splitlines()) == 1


DRIVE = "sources: {drive: {type: gdrive, folder_ids: [root1, abc_DEF-9], credentials_env: MNV_DRIVE_KEY"


def test_drive_source_fields_load(tmp_path):
    path = _write_config(tmp_path, DRIVE + "}}")
    key_file = str(tmp_path / "key.json")

    config = load_config(path, environ={"MNV_DRIVE_KEY": key_file})

    drive = config.sources["drive"]
    assert drive.type == "gdrive"
    assert drive.folder_ids == ("root1", "abc_DEF-9")
    assert drive.credentials_env == "MNV_DRIVE_KEY"
    assert drive.suffixes == DEFAULT_SUFFIXES
    assert "MNV_DRIVE_KEY" in config.credential_names
    assert "MNV_DRIVE_KEY" in config.diagnostic_credential_names
    config.validate_sources()


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            "sources: {drive: {type: gdrive, folder_ids: []}}",
            "sources.drive.folder_ids has an invalid value",
        ),
        (
            "sources: {drive: {type: gdrive, folder_ids: [\"a'b\"]}}",
            "sources.drive.folder_ids has an invalid value",
        ),
        (
            "sources: {drive: {type: gdrive, folder_ids: abc}}",
            "sources.drive.folder_ids has an invalid value",
        ),
        (
            "sources: {drive: {type: gdrive, credentials_env: 'bad name'}}",
            "sources.drive.credentials_env has an invalid value",
        ),
        ("sources: {drive: {type: gdrive, path: notes}}", "unknown key sources.drive.path"),
        ("sources: {team: {type: folder, folder_ids: [a]}}", "unknown key sources.team.folder_ids"),
        (
            "sources: {team: {type: folder, credentials_env: KEY}}",
            "unknown key sources.team.credentials_env",
        ),
        ("sources: {team: {type: folder, suffixes: []}}", "sources.team.suffixes has an invalid value"),
        (
            "sources: {team: {type: folder, suffixes: [txt]}}",
            "sources.team.suffixes has an invalid value",
        ),
        (
            "sources: {team: {type: folder, suffixes: [.a/b]}}",
            "sources.team.suffixes has an invalid value",
        ),
        ("sources: {team: {type: folder, format: ''}}", "sources.team.format has an invalid value"),
        ("sources: {team: {type: folder, path: ''}}", "sources.team.path has an invalid value"),
        ("sources: {team: {type: s3}}", "sources.team.type has an invalid type"),
        ("sources: {team: {type: folder, pth: notes}}", "unknown key sources.team.pth"),
        ("sources: [a]", "sources must be a mapping"),
        ("sources: {team: notes}", "sources.team must be a mapping"),
        ("data_dir: 5", "data_dir has an invalid value"),
    ],
)
def test_invalid_source_values_name_the_key(tmp_path, text, message):
    path = _write_config(tmp_path, text)

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={})

    assert str(error.value) == message
    assert len(str(error.value).splitlines()) == 1


@pytest.mark.parametrize("name", ["Team", "a/b", "a__b", "a.b", "-a", "a-", "a--b", "''", "1"])
def test_source_name_rule(tmp_path, name):
    path = _write_config(tmp_path, f"sources: {{{name}: {{type: folder, path: notes}}}}")

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={})

    shown = {"''": "<invalid key>"}.get(name, name)
    assert str(error.value) == f"invalid source name sources.{shown}"


def test_source_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    defaults = load_config(environ={})
    assert defaults.sources == {}
    assert defaults.data_dir == Path(".mnv")

    path = _write_config(tmp_path, "sources: {team: {type: folder, path: notes}}")
    team = load_config(path, environ={}).sources["team"]
    assert team.suffixes == DEFAULT_SUFFIXES
    assert team.format is None
    assert team.folder_ids == ()
    assert team.credentials_env is None


@pytest.mark.parametrize(
    ("declaration", "missing"),
    [
        ("{path: notes}", "type"),
        ("{type: folder}", "path"),
        ("{type: gdrive, credentials_env: KEY}", "folder_ids"),
        ("{type: gdrive, folder_ids: [root]}", "credentials_env"),
    ],
)
def test_validate_sources_reports_missing_keys(tmp_path, declaration, missing):
    path = _write_config(tmp_path, f"sources: {{team: {declaration}}}")
    config = load_config(path, environ={})

    with pytest.raises(ConfigError) as error:
        config.validate_sources()

    assert str(error.value) == f"missing required key sources.team.{missing}"


def test_config_check_reports_incomplete_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    _write_config(tmp_path, "sources: {team: {type: folder}}")

    code = main(["config", "check"])

    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        "embed: model2vec",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
        "translate: local",
    ]
    assert captured.err == "mnv: error: missing required key sources.team.path. Check mnv.yaml and retry.\n"
    assert code == 1


def test_drive_credential_value_is_redacted(tmp_path):
    secret = str(tmp_path / "synthetic-drive-key.json")
    (tmp_path / "mnv.yaml").write_text(DRIVE + f', "{secret}": harmless}}}}', encoding="utf-8")

    result = subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), "config", "check"],
        cwd=tmp_path,
        env={"MNV_HOME": os.environ["MNV_HOME"], "MNV_DRIVE_KEY": secret},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert result.stderr.splitlines() == ["mnv: error: unknown key <redacted>. Check mnv.yaml and retry."]
    assert secret not in result.stdout
    assert secret not in result.stderr


def test_superseded_source_credential_reference_releases_scalar_override(tmp_path):
    path = _write_config(
        tmp_path,
        "models: {judge: {type: openai, base_url: local, model: example}}\n"
        "sources: {drive: {type: gdrive, folder_ids: [root], "
        "credentials_env: MNV_MODELS__JUDGE__TIMEOUT_S}}\n",
    )
    environ = {
        "MNV_MODELS__JUDGE__TIMEOUT_S": "30",
        "MNV_SOURCES__DRIVE__CREDENTIALS_ENV": "'NEW_KEY'",
        "NEW_KEY": "synthetic-credential",
    }

    config = load_config(path, environ=environ)

    assert config.credential_names == {"NEW_KEY"}
    assert config.sources["drive"].credentials_env == "NEW_KEY"
    assert config.models["judge"].options["timeout_s"] == 30
    assert type(config.models["judge"].options["timeout_s"]) is int


@pytest.mark.parametrize("source_type", ["folder", "s3"])
def test_source_name_holding_a_credential_is_redacted(tmp_path, source_type):
    path = _write_config(
        tmp_path,
        "models: {answer: {type: openai, base_url: local, model: example, api_key_env: TEST_KEY}}",
    )
    environ = {
        "TEST_KEY": "SYNTHETIC_CREDENTIAL",
        "MNV_SOURCES__SYNTHETIC_CREDENTIAL__TYPE": source_type,
    }

    with pytest.raises(ConfigError) as error:
        load_config(path, environ=environ).validate_sources()

    assert str(error.value) == "invalid source name <redacted>"
    assert "synthetic_credential" not in str(error.value).lower()


@pytest.mark.parametrize(
    "declaration",
    ["[]", "{type: ftp}", "{type: folder, path: ''}"],
    ids=["not-a-mapping", "invalid-type", "invalid-value"],
)
def test_file_source_name_holding_a_credential_is_redacted(tmp_path, declaration):
    path = _write_config(
        tmp_path,
        "models: {answer: {type: openai, base_url: local, model: example, api_key_env: TEST_KEY}}\n"
        f"sources:\n  sekret-value-1: {declaration}\n",
    )
    environ = {"TEST_KEY": "sekret-value-1"}

    with pytest.raises(ConfigError) as error:
        load_config(path, environ=environ)

    assert str(error.value) == "invalid source name <redacted>"


def test_config_check_reports_unset_source_credentials_variable(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _clear_mnv_environment(monkeypatch)
    monkeypatch.delenv("DRIVE_KEY_UNSET", raising=False)
    _write_config(
        tmp_path,
        "sources: {drive: {type: gdrive, folder_ids: [root1], credentials_env: DRIVE_KEY_UNSET}}",
    )

    code = main(["config", "check"])

    captured = capsys.readouterr()
    assert len(captured.out.splitlines()) == 6
    assert captured.err == "mnv: error: sources.drive requires environment variable DRIVE_KEY_UNSET. Set it and retry.\n"
    assert code == 1
