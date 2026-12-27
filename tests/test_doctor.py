import pytest

from mnv.cli import main


def test_doctor_reports_unread_markdown_once_per_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DRIVE_CREDENTIALS", "synthetic-drive-path")
    (tmp_path / ".mnv").mkdir()
    (tmp_path / "sample.txt").write_text("[00:00:01] Ada: Check the budget.\n")
    assert main(["ingest", "sample.txt", "--embedder", "hash"]) == 0
    capsys.readouterr()
    for name in ("team", "empty", "enabled"):
        (tmp_path / name).mkdir()
    for name in ("team/notes.md", "team/other.md", "enabled/notes.md", "empty/.hidden.md"):
        (tmp_path / name).touch()
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n"
        "  team: {type: folder, path: team}\n"
        "  empty: {type: folder, path: empty}\n"
        "  enabled: {type: folder, path: enabled, suffixes: [.md]}\n"
        "  drive: {type: gdrive, folder_ids: [abc], credentials_env: DRIVE_CREDENTIALS}\n"
    )
    assert main(["doctor"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    lines = output.out.splitlines()
    assert "ok configuration" in lines
    assert "ok store" in lines
    assert "ok MCP server" in lines
    assert [line for line in lines if line.startswith("info:")] == [
        "info: team: add .md to suffixes to read Markdown files"
    ]


@pytest.mark.parametrize("value", ["f", "fail "])
def test_unread_markdown_with_status_collision(tmp_path, monkeypatch, capsys, value):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DRIVE_CREDENTIALS", value)
    (tmp_path / "notes.md").touch()
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n"
        "  team: {type: folder, path: .}\n"
        "  drive: {type: gdrive, folder_ids: [abc], credentials_env: DRIVE_CREDENTIALS}\n"
    )
    assert main(["doctor", "--offline"]) == 1
    output = capsys.readouterr()
    assert output.err == ""
    assert "fail store" in output.out.splitlines()
    notice, = [line for line in output.out.splitlines() if line.startswith("info: ")]
    assert notice.startswith("info: team: add .md to ")
    assert value not in notice.removeprefix("info: ")
