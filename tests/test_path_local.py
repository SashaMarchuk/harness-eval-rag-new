"""SEC-003 local roots and discovered files."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.config import load_config
from mnv.ingest import read_txt_dir
from mnv.mcp_server import MCPServer

UNSAFE_NAMES = (r"C:\outside.txt", r"\\host\share\outside.txt", "%2e%2e%2foutside.txt")


@pytest.mark.parametrize("entry", ["index", "ingest", "read_txt_dir", "sync", "control"])
def test_local_discovery_audit(tmp_path, entry):
    check_discovery(tmp_path, entry, only_escape=False)


@pytest.mark.parametrize("entry", ["index", "ingest"])
def test_only_escaping_link_is_reported(tmp_path, entry):
    check_discovery(tmp_path, entry, only_escape=True)


@pytest.mark.parametrize("entry", ["index", "ingest"])
def test_skipped_link_reported_before_empty_transcript_error(tmp_path, entry):
    check_discovery(tmp_path, entry, only_escape=True, empty=True)


def check_discovery(tmp_path, entry, *, only_escape, empty=False):
    folder = tmp_path / "folder"
    folder.mkdir()
    if empty:
        (folder / "empty.txt").touch()
    if not only_escape:
        (folder / "valid.txt").write_text("A: valid input\n")
        (folder / "inside.txt").symlink_to("valid.txt")
        for name in UNSAFE_NAMES:
            (folder / name).write_text("C: invalid name\n")
        if entry == "sync":
            for name in (r"C:notes", r"\\host\share", "%2e%2e%2fnotes"):
                directory = folder / name
                directory.mkdir()
                (directory / "nested.txt").write_text("C: invalid parent\n")
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "secret.txt"
    sentinel.write_text("B: outside input\n")
    (folder / "escape.txt").symlink_to(sentinel)
    if not only_escape:
        (folder / "linked.txt").symlink_to(outside, target_is_directory=True)
    (tmp_path / "root").symlink_to(folder, target_is_directory=True)
    (tmp_path / "mnv.yaml").write_text("sources:\n  team:\n    type: folder\n    path: root\n")
    result = subprocess.run(
        [sys.executable, "-c", """
import json
import sys
from pathlib import Path
from mnv.cli import main
from mnv.ingest import read_txt_dir

entry = sys.argv[1]
outside = Path("outside").resolve()
folder = Path("folder").resolve()
events = []
opened = set()

def audit(event, args):
    if event == "open" and not isinstance(args[0], int):
        path = Path(args[0]).resolve()
        if path.is_relative_to(folder):
            opened.add(str(path.relative_to(folder)))
        if path.is_relative_to(outside):
            events.append([str(path), args[2]])

sys.addaudithook(audit)
try:
    if entry == "control":
        Path("root/escape.txt").read_bytes()
    elif entry == "read_txt_dir":
        print([p.name for p, _ in read_txt_dir("root")])
    else:
        commands = {"index": ["index", "root"], "ingest": ["ingest", "root", "--embedder", "hash"],
                    "sync": ["sync"]}
        assert main(commands[entry]) == int(sys.argv[2])
finally:
    print(json.dumps([events, sorted(opened)]))
""", entry, str(int(only_escape))],
        cwd=tmp_path, stdout=subprocess.PIPE, text=True, check=False,
        stderr=subprocess.STDOUT if empty else subprocess.PIPE,
    )
    output, _, events = result.stdout.rstrip().rpartition("\n")
    log, opened = json.loads(events)
    if empty:
        assert opened == ["empty.txt"]
    else:
        assert opened == ([] if only_escape or entry == "control" else ["valid.txt"])
    if entry == "control":
        assert len(log) == 1
        path, flags = log[0]
        assert path == str(sentinel.resolve())
        assert isinstance(flags, int)
    else:
        assert log == []
        if empty:
            operation = "ingest" if entry == "index" else entry
            assert output.splitlines() == [
                f"skipped\t{operation}\tescape.txt",
                "mnv: error: cannot read empty.txt: no utterances. Check the input path and file permissions.",
            ]
        elif only_escape:
            assert "skipped" in result.stderr and "escape.txt" in result.stderr
            assert "no " in result.stderr and "transcripts" in result.stderr
        elif entry != "read_txt_dir":
            assert "skipped" in output and "escape.txt" in output and "linked.txt" in output
            for name in UNSAFE_NAMES:
                assert name in output or repr(name) in output
            if entry == "sync":
                assert "skipped\tteam\t%2e%2e%2fnotes/" in output
        if not only_escape and entry == "index":
            assert "meetings: 2" in output
        elif not only_escape and entry in {"read_txt_dir", "ingest"}:
            assert "inside" in output and "valid" in output
    assert result.returncode == 0, result.stderr
    assert sentinel.read_text() == "B: outside input\n"
    assert (folder / "escape.txt").is_symlink()


def test_local_discovery_checks_before_file_probe(tmp_path, monkeypatch):
    folder = tmp_path / "folder"
    folder.mkdir()
    outside = tmp_path / "external.txt"
    outside.write_text("A: outside input\n")
    (folder / "escape.txt").symlink_to(outside)
    original = Path.is_file

    def guarded(path):
        assert path.name != "escape.txt"
        return original(path)

    monkeypatch.setattr(Path, "is_file", guarded)
    assert read_txt_dir(folder) == []


@pytest.mark.parametrize("form", ["absolute", "parent", "symlink"])
def test_local_authority(tmp_path, monkeypatch, capsys, form):
    """Exercise every CLI path option through a real file, store or output folder."""
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    root = tmp_path / "local"
    root.mkdir()
    (work / "alias").symlink_to(root, target_is_directory=True)
    prefix = {"absolute": root, "parent": Path("../local"), "symlink": Path("alias")}[form]
    folder = root / "notes"
    folder.mkdir()
    transcript = folder / "sample.txt"
    transcript.write_text("A: valid input\n")
    (root / "settings.yaml").write_text(
        f"data_dir: {prefix}/records\nindex_dir: {prefix}/stores\n"
        f"sources:\n  team: {{type: folder, path: {prefix}/notes}}\n"
        "collections:\n  team: {}\nmodels:\n  embed: {type: hash}\n"
        "answer:\n  min_similarity: 1.0\n"
    )
    config = str(prefix / "settings.yaml")
    cfg = load_config(config)
    assert cfg.data_dir.resolve() == root / "records"
    assert cfg.index_dir.resolve() == root / "stores"
    assert Path(cfg.sources["team"].path).resolve() == folder

    def run(*args):
        code = main(["--config", config, *args])
        output = capsys.readouterr()
        assert code == 0, (args, output.err)
        return output.out

    assert "sample.txt" in run("sync")
    assert str(transcript.resolve()) in run("add", str(prefix / "notes/sample.txt"))
    with closing(sqlite3.connect(root / "records/manifest.sqlite")) as db:
        assert db.execute("SELECT source_file_id FROM files WHERE origin='add'").fetchone() == (
            str(transcript.resolve()),
        )
    (root / "index").mkdir()
    (work / "index").symlink_to(root / "index", target_is_directory=True)
    assert "meetings: 1" in run("index", str(prefix / "notes"))
    assert (root / "index/layers.duckdb").is_file()
    store = str(prefix / "stores/team")
    assert "sample" in run("ingest", str(prefix / "notes/sample.txt"), "--store", store)
    assert (root / "stores/team/layers.duckdb").is_file()
    (work / "direct.txt").symlink_to(transcript)
    assert "direct" in run("ingest", "direct.txt", "--store", str(prefix / "direct-store"))
    monkeypatch.setattr(MCPServer, "run", lambda self, transport: None)
    for option, target in [("--store", store), ("--index-dir", str(prefix / "stores"))]:
        assert "valid input" in run("find", "valid", option, target)
        assert "valid input" in run("show", "sample", option, target)
        run("mcp", option, target)
    assert "valid input" in run("semantic", "valid", "--store", store)
    assert "valid input" in run("ask", "unrelated topic", "--store", store, "--json")
    (root / "questions.json").write_text(
        '[{"question":"valid","meeting_id":"sample","utterance_id":"sample:u1"}]'
    )
    assert "meeting_hit@1: 1.00" in run(
        "eval", "--file", str(prefix / "questions.json"), "--store", store
    )
    (root / "gold.jsonl").write_text(
        '{"qid":"q1","query":"valid","relevant":[{"meeting_id":"sample","first":1,"last":1}]}\n'
    )
    gold = ["eval", "retrieval", "--gold", str(prefix / "gold.jsonl"), "--json", "--dry-run"]
    assert json.loads(run(*gold, "--replay", str(prefix / "replay")))["n"] == 1
    assert main([*gold, "--compare", config, config]) == 0
