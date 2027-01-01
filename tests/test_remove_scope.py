"""STO-004: leftovers, locks, later ingests and stores outside the plain layout."""

import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main

WORD = "zanzibarquartz"
HASH = "models: {embed: {type: hash}}\nlanguage: {mode: multilingual}\n"
CONFIG = HASH + (
    "sources: {team: {type: folder, path: originals}}\n"
    "collections: {first: {}, second: {}}\n"
    "routing: {rules: [{folder: team/, collection: first}]}\n"
)


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(CONFIG)
    folder = Path("originals/team")
    folder.mkdir(parents=True)
    (folder / "one.txt").write_text(f"Anna: {WORD}\n")
    (folder / "two.txt").write_text("Anna: budget review\n")
    return folder


def run(*args, status=0):
    assert main([str(arg) for arg in args]) == status, args


def killed(function, *args):
    """Run one command in a process that dies where `function` would publish a store."""
    script = (
        "import os, shutil, sys\n"
        "from mnv.cli import main\n"
        f"os.{function} = lambda source, target, *a, _real=os.{function}, **kw: (\n"
        "    os._exit(9) if str(target).endswith('layers.duckdb') else _real(source, target, *a, **kw))\n"
        "main(sys.argv[1:])\n"
    )
    result = subprocess.run([sys.executable, "-c", script, *map(str, args)], check=False, capture_output=True, timeout=60)
    assert result.returncode == 9, result


def limited(*args):
    """Run one command that must not wait for a lock it holds itself."""
    code = "import sys; from mnv.cli import main; sys.exit(main(sys.argv[1:]))"
    return subprocess.run([sys.executable, "-c", code, *map(str, args)], check=False, capture_output=True, text=True, timeout=30)


def ids(root):
    with closing(duckdb.connect(str(Path(root) / "layers.duckdb"), read_only=True)) as conn:
        return {row[0] for row in conn.execute("SELECT meeting_id FROM meetings").fetchall()}


def holding(word=WORD, *roots):
    return [path for root in roots or ("index", ".mnv") for path in Path(root).rglob("*")
            if path.is_file() and word.encode() in path.read_bytes()]


@pytest.mark.parametrize("selector", [[], ["--store", "index"]], ids=["all", "store"])
def test_interrupted_first_ingest(project, capsys, selector):
    killed("link", "ingest", project, "--store", "index")
    assert holding()
    run("ingest", project, "--store", "index")
    capsys.readouterr()
    run("remove", "one", *selector, status=1)
    assert "would remove index/.layers-" in capsys.readouterr().out
    run("remove", "one", *selector, "--yes")
    assert not holding()
    assert ids("index") == {"two"}


@pytest.mark.parametrize("selector", [[], ["--collection", "first"]], ids=["all", "collection"])
def test_interrupted_first_build(project, capsys, selector):
    run("sync")
    killed("replace", "build")
    assert holding(WORD, "index")
    assert not Path("index/first/layers.duckdb").exists()
    if selector:
        run("ingest", project, "--store", "index/first")
    run("remove", "one", *selector, "--yes")
    assert not holding()


def test_leftover_that_cannot_go_is_named(project, capsys):
    run("ingest", project, "--store", "index")
    target = Path("elsewhere")
    target.mkdir()
    (target / "mine.txt").write_text("keep")
    Path("index/.layers-link").symlink_to(target.resolve(), target_is_directory=True)
    run("remove", "one", "--yes")
    assert "kept index/.layers-link" in capsys.readouterr().out
    assert (target / "mine.txt").read_text() == "keep"


def test_interrupted_cache_writes(project, monkeypatch, capsys):
    """New temporary files carry the prefix of the tool; an older one stays and is named."""
    from mnv import enrich_cache, translation

    run("sync")
    run("build")
    translations, summaries = Path("index/.translations"), Path(".mnv/enrich-cache")
    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", lambda *args: (_ for _ in ()).throw(OSError("stopped")))
        patch.setattr(Path, "unlink", lambda *args, **kwargs: None)
        with pytest.raises(OSError):
            translation._save(translations / ("a" * 64), WORD)
        with pytest.raises(OSError):
            enrich_cache.write_entry(summaries, "b" * 64, {"reply": WORD})
    assert len(holding(WORD, translations, summaries)) == 2
    for folder in (translations, summaries):
        (folder / "tmpolder").write_text("older")
    run("remove", "one", "--yes")
    output = capsys.readouterr().out
    assert not holding()
    for folder in (translations, summaries):
        assert [path.name for path in folder.iterdir()] == ["tmpolder"]
        assert f"kept {folder / 'tmpolder'}" in output


@pytest.mark.parametrize("data_dir,selector", [
    (".mnv", ["--store", ".mnv"]),
    ("index", []),
    ("index/first", []),
    ("index/first", ["--collection", "first"]),
    ("index/second", ["--store", "index/second"]),
])
def test_data_folder_is_a_store(project, data_dir, selector):
    with Path("mnv.yaml").open("a") as stream:
        stream.write(f"data_dir: {data_dir}\n")
    run("sync")
    run("build")
    store = selector[1] if selector[:1] == ["--store"] else data_dir
    run("ingest", project, "--store", store)
    result = limited("remove", "one", *selector, "--yes")
    assert result.returncode == 0, result
    assert ids(store) == {"two"}


def test_named_ingest_separates_an_old_alias(project, capsys):
    """A record from before the restore never links the restored file to another ID."""
    run("sync")
    run("build")
    other = project / "sub" / "one.txt"
    other.parent.mkdir()
    other.write_text("Anna: amberpeak\n")
    run("sync")
    run("build")
    [alias] = [name for name in ids("index/first") if name.startswith("one-")]
    run("ingest", other, "--store", "index/second")
    run("remove", alias, "--yes")
    run("ingest", other, "--store", "elsewhere")
    run("sync")
    run("build")
    assert ids("index/first") == {"one", "two", alias}
    run("remove", "one", "--yes")
    assert ids("index/first") == {"two", alias}
    assert holding("amberpeak", ".mnv")


def test_named_ingest_restores_every_store(project, capsys):
    run("sync")
    run("build")
    run("remove", "one", "--store", "index/first", "--yes")
    run("ingest", project / "one.txt", "--store", "index/second")
    run("build")
    assert "one" in ids("index/first")


@pytest.mark.parametrize("name", ["one", "One Two"])
@pytest.mark.parametrize("selector", [[], ["--collection", "first"], ["--store", "index/first"]],
                         ids=["all", "collection", "store"])
@pytest.mark.parametrize("command", ["ingest", "add"])
def test_restore_of_a_row_without_a_source(project, capsys, name, selector, command):
    """A store of an earlier release knows no sources, so its record holds the ID alone."""
    source = project / f"{name}.txt"
    (project / "one.txt").rename(source)
    run("sync")
    run("build")
    with closing(duckdb.connect("index/first/layers.duckdb")) as conn:
        conn.execute("DROP TABLE active_sources")
        conn.execute("DELETE FROM store_info WHERE starts_with(key, 'ingest_source:')")
    meeting = name.lower().replace(" ", "-")
    run("remove", meeting, *selector, "--yes")
    run("sync")
    run("build")
    assert ids("index/first") == {"two"}
    if command == "ingest":
        run("ingest", source, "--store", "index")
    else:
        run("add", source)
    run("sync")
    run("build")
    # After an add, the upload can hold the plain ID and the synced row a longer one.
    assert any(stored.startswith(meeting) for stored in ids("index/first"))


def _summaries(project, monkeypatch):
    from mnv import enrich

    def summarize(config, budget, prompt, schema, check):
        text = WORD if WORD in prompt["content"] else "budget review"
        if schema == enrich.MEETING_SCHEMA:
            return {"summary": f"They discuss the {text}."}
        return {"summary": f"They discuss the {text}.", "title": "Plan", "items": []}

    monkeypatch.setattr(enrich, "_summarize", summarize)
    Path("mnv.yaml").write_text(CONFIG.replace(
        "embed: {type: hash}", "embed: {type: hash}, summarize: {type: command, argv: [unused]}"))
    for command in ("sync", "build", "enrich"):
        run(command)


def test_summaries_of_a_dropped_collection(project, monkeypatch, capsys):
    _summaries(project, monkeypatch)
    cache = Path(".mnv/enrich-cache")
    before = {path: path.read_text() for path in cache.iterdir()}
    assert len(before) == 4
    settings = Path("mnv.yaml")
    settings.write_text(settings.read_text().replace("first: {}, ", "").replace("collection: first", "collection: second"))
    # The store on disk still holds both meetings, so their summaries stay, also after a removal elsewhere.
    run("ingest", project / "one.txt", "--store", "ext")
    for command in (("enrich", "--prune"), ("remove", "one", "--store", "ext", "--yes")):
        capsys.readouterr()
        run(*command)
        assert {path: path.read_text() for path in cache.iterdir()} == before
    assert "one stays in index/first/layers.duckdb" in capsys.readouterr().out
    run("remove", "one", "--yes")
    assert ids("index/first") == {"two"}
    left = {path: path.read_text() for path in cache.iterdir()}
    assert len(left) == 2
    assert WORD not in repr(left)
    assert left.items() <= before.items()


def test_summaries_without_a_store(project, monkeypatch, capsys):
    _summaries(project, monkeypatch)
    import shutil

    shutil.rmtree("index")
    names = [path.name for path in Path(".mnv/enrich-cache").iterdir()]
    capsys.readouterr()
    run("remove", "one", "--yes")
    output = capsys.readouterr().out
    assert not list(Path(".mnv/enrich-cache").iterdir())
    assert all(name in output for name in names)


@pytest.mark.parametrize("selector", [[], ["--store", "index"], ["--collection", "first"]],
                         ids=["all", "store", "collection"])
def test_linked_store_folder(project, selector):
    Path("disk").mkdir()
    Path("index").symlink_to("disk", target_is_directory=True)
    run("sync")
    run("build")
    run("ingest", project, "--store", "index")
    run("remove", "one", *selector, "--yes")
    assert Path("index").is_symlink()
    assert ids("index") == {"two"}
    if selector[:1] != ["--store"]:
        assert ids("index/first") == {"two"}
        assert not holding(WORD, "disk", ".mnv")


def test_linked_database_is_refused(project, capsys):
    run("ingest", project, "--store", "index")
    database = Path("index/layers.duckdb")
    database.rename("index/moved.duckdb")
    database.symlink_to("moved.duckdb")
    run("remove", "one", "--yes", status=1)
    assert ids("index") == {"one", "two"}


def test_build_after_an_interrupted_removal(project, monkeypatch, capsys):
    run("sync")
    run("build")
    killed("replace", "remove", "one", "--yes")
    assert "one" in ids("index/first")
    capsys.readouterr()
    run("build")
    output = capsys.readouterr().out
    assert "one: unchanged" not in output
    assert (
        "one was removed, but a copy stays in index/first/layers.duckdb. Run mnv remove one to remove every copy.\n"
    ) in output
    assert "two: unchanged" in output
    run("remove", "one", "--yes")
    capsys.readouterr()
    run("build")
    assert "mnv remove" not in capsys.readouterr().out


def test_names_are_escaped(project, capsys):
    run("sync")
    run("build")
    folder = Path("index/first/.translations")
    folder.mkdir(exist_ok=True)
    (folder / "a\nremoved everything\x1b[2J.txt").write_text("mine")
    capsys.readouterr()
    run("remove", "one", "--yes")
    output = capsys.readouterr().out
    assert "kept index/first/.translations/a\\nremoved everything\\x1b[2J.txt\n" in output
    assert "\x1b" not in output
    (folder / "link\x1b[2J").symlink_to("missing")
    run("remove", "two", "--yes", status=1)
    assert "link\\x1b[2J" in capsys.readouterr().err


def test_summary_entry_left_by_another_tool(project, monkeypatch):
    """An entry that no store owns goes, also when its content is not valid."""
    _summaries(project, monkeypatch)
    entry = Path(".mnv/enrich-cache") / ("c" * 64 + ".json")
    entry.write_text(json.dumps({"source": "unknown", "reply": {"summary": WORD}}))
    run("remove", "one", "--yes")
    assert not entry.exists()


@pytest.mark.parametrize("command", ["add", "ingest"])
def test_another_spelling_is_the_same_file(project, capsys, command):
    """On a disk that ignores letter case, both spellings name one file (STO-004)."""
    other = Path("ORIGINALS/TEAM")
    if not other.exists():
        pytest.skip("the file system tells the names apart")
    Path("mnv.yaml").write_text(CONFIG.replace("rules: [", "rules: [{source: upload, collection: first}, "))
    if command == "add":
        run("add", other / "ONE.txt")
        run("build")
    else:
        run("ingest", other / "ONE.txt", "--store", "index/first")
    [meeting] = ids("index/first")
    run("remove", meeting, "--yes")
    for folder in (project, other):
        capsys.readouterr()
        run("ingest", folder, "--store", "index/first")
        assert "one: removed" in capsys.readouterr().out
    capsys.readouterr()
    run("sync")
    run("build")
    assert "removed\tteam\tteam/one.txt" in capsys.readouterr().out
    assert ids("index/first") == {"two"}
    assert not holding()
    run(command, other / "ONE.txt", *(["--store", "index/first"] if command == "ingest" else []))
    run("build")
    assert len(ids("index/first")) == 2


def test_stored_path_goes_too(project):
    run("ingest", project, "--store", "index")

    def paths():
        with closing(duckdb.connect("index/layers.duckdb", read_only=True)) as conn:
            rows = conn.execute("SELECT key FROM store_info WHERE starts_with(key, 'ingest_source:')").fetchall()
        return {key for key, in rows}

    assert paths() == {"ingest_source:one", "ingest_source:two"}
    run("remove", "one", "--yes")
    assert paths() == {"ingest_source:two"}


@pytest.mark.parametrize("selector", [[], ["--store", "index/first"], ["--collection", "first"]],
                         ids=["all", "store", "collection"])
@pytest.mark.parametrize("same", [True, False], ids=["same-file", "same-id"])
def test_store_of_the_data_folder_is_not_in_a_project(project, capsys, same, selector):
    """A project removal leaves that store alone. It names a copy of the same file, not a row with the same ID."""
    home = Path(os.environ["MNV_HOME"])
    file = project / "one.txt"
    if not same:
        file = Path("other/one.txt")
        file.parent.mkdir()
        file.write_text("Anna: amberpeak\n")
    run("ingest", file, "--store", home)
    run("sync")
    run("build")
    before = (home / "layers.duckdb").read_bytes()
    capsys.readouterr()
    run("remove", "one", *selector, status=1)
    preview = capsys.readouterr().out
    run("remove", "one", *selector, "--yes")
    output = capsys.readouterr().out
    assert (home / "layers.duckdb").read_bytes() == before
    assert ids("index/first") == {"two"}
    line = f"one stays in {home / 'layers.duckdb'}. Run mnv remove one --store {home} to remove it there."
    for text in (preview, output):
        assert (line in text.splitlines()) == same
        assert same or str(home) not in text


def test_folder_without_a_project_store(project, capsys):
    Path("mnv.yaml").write_text(HASH)
    home = Path(os.environ["MNV_HOME"])
    run("ingest", project)
    assert ids(home) == {"one", "two"}
    run("remove", "one", "--yes")
    assert ids(home) == {"two"}
    assert not holding(WORD, home)


def test_store_of_a_dropped_collection_is_in_scope(project):
    run("ingest", project, "--store", "index/old")
    run("remove", "one", "--yes")
    assert ids("index/old") == {"two"}


def test_unreadable_store_outside_the_scope(project, capsys):
    home = Path(os.environ["MNV_HOME"])
    home.mkdir()
    (home / "layers.duckdb").write_text("garbage")
    run("ingest", project, "--store", "index/first")
    capsys.readouterr()
    run("remove", "one", "--yes")
    assert f"cannot read {home / 'layers.duckdb'}. It can still hold a copy." in capsys.readouterr().out
    assert ids("index/first") == {"two"}


@pytest.fixture
def desks(project, monkeypatch):
    """Two working folders that share the store of the user's data folder."""
    source = project.resolve()
    folders = {}
    for name in "AB":
        folder = Path("desks", name)
        folder.mkdir(parents=True)
        (folder / "mnv.yaml").write_text(HASH)
        folders[name] = folder.resolve()
    return source, lambda name: monkeypatch.chdir(folders[name])


def test_record_of_one_folder_holds_in_another(desks, capsys):
    source, work_in = desks
    home = Path(os.environ["MNV_HOME"])
    work_in("A")
    run("ingest", source)
    run("remove", "one", "--yes")
    for name in "BA":
        work_in(name)
        capsys.readouterr()
        run("ingest", source)
        assert "one: removed" in capsys.readouterr().out
        assert ids(home) == {"two"}
    work_in("B")
    run("ingest", source / "one.txt")
    for name in "ABA":
        work_in(name)
        (source / "one.txt").write_text(f"Anna: {WORD} {name}\n")
        capsys.readouterr()
        run("ingest", source)
        assert "removed" not in capsys.readouterr().out
        assert ids(home) == {"one", "two"}
        assert holding(f"{WORD} {name}", home)


def test_record_keeps_a_build_of_another_project_out(project, monkeypatch, capsys):
    """Two projects share an index folder. Each has its own manifest."""
    index = Path("shared").absolute()
    config = CONFIG.replace("path: originals", f"path: {project.parent.resolve()}") + f"index_dir: {index}\n"
    for name in "AB":
        Path(name).mkdir()
        Path(name, "mnv.yaml").write_text(config)
    base = Path.cwd()
    for name in "AB":
        monkeypatch.chdir(base / name)
        run("sync")
        run("build")
    monkeypatch.chdir(base / "A")
    run("remove", "one", "--yes")
    monkeypatch.chdir(base / "B")
    capsys.readouterr()
    run("sync")
    run("build")
    assert "removed" in capsys.readouterr().out
    assert ids(index / "first") == {"two"}


@pytest.mark.parametrize("command", ["ingest", "add"])
@pytest.mark.parametrize("place", ["index/second", "home"])
def test_unreadable_store_does_not_stop_a_named_file(project, capsys, command, place):
    folder = Path(os.environ["MNV_HOME"]) if place == "home" else Path(place)
    folder.mkdir(parents=True)
    (folder / "layers.duckdb").write_text("garbage")
    capsys.readouterr()
    run(command, project / "one.txt", *(["--store", "ext"] if command == "ingest" else []))
    warning, = [line for line in capsys.readouterr().err.splitlines() if "layers.duckdb" in line]
    assert warning == f"mnv: warning: cannot read {folder / 'layers.duckdb'}. It can still hold a removal record of this file."
    if command == "ingest":
        assert ids("ext") == {"one"}
    assert (folder / "layers.duckdb").read_text() == "garbage"


def test_unreadable_target_stops_before_any_write(project, capsys):
    Path("mnv.yaml").write_text(CONFIG.replace("rules: [", "rules: [{source: upload, collection: first}, "))
    run("add", project / "one.txt")
    run("remove", "one", "--yes")
    Path("ext").mkdir()
    Path("ext/layers.duckdb").write_text("garbage")
    before = Path(".mnv/manifest.sqlite").read_bytes()
    capsys.readouterr()
    run("ingest", project / "one.txt", "--store", "ext", status=1)
    assert len(capsys.readouterr().err.splitlines()) == 1
    assert Path("ext/layers.duckdb").read_text() == "garbage"
    assert Path(".mnv/manifest.sqlite").read_bytes() == before


@pytest.mark.parametrize("selector", [[], ["--store", "index"]], ids=["all", "store"])
def test_only_leftovers(project, capsys, selector):
    killed("link", "ingest", project, "--store", "index")
    Path("index/index.json").write_text('{"version":1,"params":{},"meetings":[],"chunks":[],"postings":{}}')
    [leftover] = Path("index").glob(".layers-*")
    run("remove", "one", *selector, status=1)
    error = capsys.readouterr().err
    assert "meeting not found: one" in error and f"would remove {leftover}" in error
    assert leftover.exists()
    run("remove", "one", *selector, "--yes", status=1)
    error = capsys.readouterr().err
    assert "meeting not found: one" in error and f"; removed {leftover}" in error
    assert not holding(WORD, "index")
    assert Path("index/index.json").exists()
    run("remove", "one", *selector, "--yes", status=1)
    assert "removed" not in capsys.readouterr().err


def uncheckpointed(store):
    """Stop a writer after its commit, before DuckDB moves the change into the store file."""
    code = (
        "import duckdb, os, sys\n"
        "conn = duckdb.connect(sys.argv[1])\n"
        "conn.execute(\"SET checkpoint_threshold = '1GB'\")\n"
        "conn.execute(\"INSERT INTO store_info VALUES ('probe', 'x')\")\n"
        "os._exit(0)\n"
    )
    subprocess.run([sys.executable, "-c", code, str(Path(store, "layers.duckdb"))], check=True, timeout=60)
    assert Path(store, "layers.duckdb.wal").exists()


def probe(store):
    with closing(duckdb.connect(str(Path(store, "layers.duckdb")), read_only=True)) as conn:
        return conn.execute("SELECT value FROM store_info WHERE key = 'probe'").fetchall()


def test_uncheckpointed_store(project, capsys):
    run("ingest", project, "--store", "index")
    uncheckpointed("index")
    capsys.readouterr()
    run("remove", "one", "--yes", status=1)
    assert ("store index/layers.duckdb has unsaved changes. Run mnv ingest with one of your files and "
            "--store index, then repeat the removal") in capsys.readouterr().err
    run("ingest", project / "two.txt", "--store", "index")
    run("remove", "one", "--yes")
    assert ids("index") == {"two"}
    assert probe("index")


@pytest.mark.parametrize("command", ["build", "add", "remove", "preview", "ingest", "unchanged"])
def test_torn_log_changes_nothing(project, capsys, command):
    """DuckDB opens a store beside a log that ends inside its first record, and keeps that log."""
    store = Path("index/first")
    run("sync")
    run("build")
    run("remove", "two", "--store", store, "--yes")
    uncheckpointed(store)
    log = store / "layers.duckdb.wal"
    log.write_bytes(log.read_bytes()[:40])
    if command in ("build", "ingest"):
        (project / "one.txt").write_text("Anna: amberpeak\n")
        run("sync")
    before = {path: path.read_bytes() for path in store.iterdir() if path.is_file()}
    capsys.readouterr()
    run(*{
        "build": ["build"],
        "add": ["add", project / "two.txt"],
        "remove": ["remove", "one", "--yes"],
        "preview": ["remove", "one"],
    }.get(command, ["ingest", project / "one.txt", "--store", store]), status=1)
    error, = capsys.readouterr().err.splitlines()
    assert "store index/first/layers.duckdb" in error
    assert ("the last change was not written completely. Move index/first/layers.duckdb.wal away "
            "to open the store without it") in error
    assert {path: path.read_bytes() for path in store.iterdir() if path.is_file()} == before
    log.rename("torn.wal")
    run("remove", "one", "--yes")
    assert ids(store) == set()


def test_build_keeps_changes_that_are_not_in_the_store_file(project):
    run("sync")
    run("build")
    uncheckpointed("index/first")
    (project / "one.txt").write_text("Anna: amberpeak\n")
    run("sync")
    run("build")
    assert probe("index/first")
    assert ids("index/first") == {"one", "two"}


def test_command_of_the_note_keeps_the_new_meeting(project, capsys):
    """The note about a kept old meeting names a command that removes only that meeting."""
    import shlex

    run("sync")
    run("build")
    with closing(duckdb.connect("index/first/layers.duckdb")) as conn:
        conn.execute("DROP TABLE active_sources")
    (project / "one.txt").write_text("Anna: amberpeak\n")
    capsys.readouterr()
    run("ingest", project / "one.txt", "--store", "index/first")
    command = capsys.readouterr().err.splitlines()[0].split("earlier version: mnv ")[1]
    run(*shlex.split(command), "--yes")
    [kept] = ids("index/first") - {"two"}
    assert kept != "one"
    assert not holding(WORD, "index/first")
    # The record of the old row has an ID alone. It does not keep out a file with a known path.
    (project / "one.txt").write_text("Anna: silverpeak\n")
    run("ingest", project, "--store", "index/first")
    assert ids("index/first") == {"two", kept}
    assert holding("silverpeak", "index/first")
    run("sync")
    run("build")
    assert ids("index/first") == {"two", kept}


def test_folder_and_named_file_in_one_call(project, capsys):
    run("ingest", project, "--store", "index")
    for name in ("one", "two"):
        run("remove", name, "--yes")
    capsys.readouterr()
    run("ingest", project, project / "one.txt", "--store", "index")
    assert "two: removed" in capsys.readouterr().out
    assert ids("index") == {"one"}


def test_build_names_a_copy_outside_the_selected_source(project, capsys):
    """The line of the build is also true for a copy that the removal left on purpose."""
    run("sync")
    run("build")
    run("ingest", project / "one.txt", "--store", "index/second")
    with closing(duckdb.connect("index/second/layers.duckdb")) as conn:
        conn.execute("DROP TABLE active_sources")
        conn.execute("DELETE FROM store_info WHERE starts_with(key, 'ingest_source:')")
    run("remove", "one", "--collection", "first", "--yes")
    capsys.readouterr()
    run("build")
    assert (
        "one was removed, but a copy stays in index/second/layers.duckdb. Run mnv remove one to remove every copy.\n"
    ) in capsys.readouterr().out
    run("remove", "one", "--yes")
    assert not holding()


# A system without fcntl. Its msvcrt locks one byte range of a file until the file is closed.
WINDOWS_LOCKS = """
import asyncio  # The standard library picks its own system calls before the swap.
import os
import sys
import types

held = {}

def locking(fd, mode, size):
    assert (mode, size) == (2, 1)
    place = os.fstat(fd).st_ino, os.lseek(fd, 0, os.SEEK_CUR)
    if place in held.values():
        raise PermissionError(13, "Permission denied")
    held[fd] = place

def close(fd, real=os.close):
    held.pop(fd, None)
    real(fd)

os.close = close
sys.modules["fcntl"] = None
sys.modules["msvcrt"] = types.SimpleNamespace(LK_NBLCK=2, locking=locking)
from pathlib import Path
from mnv.build import BuildError, store_locks
from mnv.cli import main

data, store = Path(sys.argv[1]), Path(sys.argv[2])
for command in (["sync"], ["build"], ["ingest", "originals", "--store", str(store)],
                ["remove", "one", "--yes"], ["add", "originals/team/one.txt"],
                ["ingest", "originals/team/one.txt", "--store", str(store)],
                ["remove", "one", "--store", str(store), "--yes"]):
    assert main(command) == 0, command
with store_locks([store, store], data):
    try:
        with store_locks([store], data):
            print("locked twice")
    except BuildError as exc:
        print(exc)
"""


@pytest.mark.parametrize("data_dir", [".mnv", "index/first"])
def test_removal_without_fcntl(project, data_dir):
    with Path("mnv.yaml").open("a") as stream:
        stream.write(f"data_dir: {data_dir}\n")
    result = subprocess.run(
        [sys.executable, "-c", WINDOWS_LOCKS, data_dir, "index/first"],
        check=False, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == "a build is running"
    assert ids("index/first") == {"two"}


def test_manifest_writer_waits_for_another(project):
    from threading import Event, Thread

    from mnv.manifest import writer_lock

    run("sync")
    entered = Event()

    def second():
        with writer_lock(Path(".mnv")):
            entered.set()

    thread = Thread(target=second)
    with writer_lock(Path(".mnv")):
        thread.start()
        assert not entered.wait(0.3)
    thread.join(timeout=10)
    assert entered.is_set()
