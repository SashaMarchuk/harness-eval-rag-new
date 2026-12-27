from mnv.cli import main


def test_doctor_reports_unread_markdown_once_per_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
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
    assert output.out.splitlines() == [
        "info: team: add .md to suffixes to read Markdown files"
    ]
