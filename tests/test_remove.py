"""Offline removal tests for STO-004."""

from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main


def snapshot(directory=Path("index")):
    with closing(duckdb.connect(str(directory / "layers.duckdb"), read_only=True)) as db:
        return {
            table: db.execute(f'SELECT * FROM "{table}" ORDER BY ALL').fetchall()
            for table, in db.execute("SHOW TABLES").fetchall()
        }


def forget_sources(database):
    """Make the rows look like those of a release that kept no source."""
    with closing(duckdb.connect(str(database))) as db:
        db.execute("DROP TABLE active_sources")
        db.execute("DELETE FROM store_info WHERE starts_with(key, 'ingest_source:')")


def stored_ids(store, source):
    """The meeting IDs that one file has in a store."""
    from mnv.removal_ids import path_key, stored_sources

    with closing(duckdb.connect(str(Path(store) / "layers.duckdb"), read_only=True)) as db:
        return sorted(name for name, key in stored_sources(db).items() if key == path_key(Path(source)))


@pytest.fixture
def standalone(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: index\n")
    folder = Path("originals")
    folder.mkdir()
    (folder / "one.txt").write_text("Anna: zanzibarquartz\n")
    (folder / "two.txt").write_text("Anna: surviving transcript\n")
    assert main(["ingest", str(folder), "--embedder", "hash"]) == 0
    return folder


def test_standalone_preview_and_duplicate(standalone, capsys):
    with closing(duckdb.connect("index/layers.duckdb")) as db:
        db.execute("UPDATE meetings SET duplicate_of = 'one' WHERE meeting_id = 'two'")
    before = snapshot()
    files = {p: p.read_bytes() for p in Path(".").rglob("*") if p.is_file()}
    capsys.readouterr()
    assert main(["remove", "one"]) == 1
    output = capsys.readouterr().out
    assert "two" in output and "would" in output and "original" in output.lower()
    assert files == {p: p.read_bytes() for p in Path(".").rglob("*") if p.is_file()}
    assert main(["remove", "one", "--yes"]) == 0
    assert "same text" in capsys.readouterr().out
    after = snapshot()
    assert "zanzibarquartz" not in repr(after)
    assert len(after["meetings"]) == 1
    assert after["meetings"][0] == tuple(None if x == "one" else x for x in before["meetings"][1])
    assert (standalone / "one.txt").read_text() == "Anna: zanzibarquartz\n"


def test_direct_edited_reingest(standalone, capsys):
    assert main(["remove", "one", "--yes"]) == 0
    path = standalone / "one.txt"
    path.write_text("Anna: edited transcript\n")
    capsys.readouterr()
    args = ["ingest", str(standalone), "--embedder", "hash"]
    assert main(args) == 0
    assert "one: removed" in capsys.readouterr().out
    assert len(snapshot()["meetings"]) == 1
    assert main(["ingest", str(path), "--embedder", "hash"]) == 0
    assert len(snapshot()["meetings"]) == 2
    assert not snapshot()["removed_meetings"]


def test_selection_and_direct_edited(standalone, capsys):
    other = Path("other")
    other.mkdir()
    copy = other / "one.txt"
    copy.write_bytes((standalone / "one.txt").read_bytes())
    assert main(["ingest", str(copy), "--store", "second", "--embedder", "hash"]) == 0
    before = snapshot(Path("second"))
    assert main(["remove", "one", "--store", "index", "--yes"]) == 0
    assert snapshot(Path("second")) == before
    assert main(["ingest", str(other), "--embedder", "hash"]) == 0
    assert len(snapshot()["meetings"]) == 2
    assert len(snapshot()["removed_meetings"]) == 1
    assert main(["ingest", str(standalone / "one.txt"), "--embedder", "hash"]) == 0
    assert not snapshot()["removed_meetings"]
    capsys.readouterr()
    assert main(["ingest", str(standalone), "--embedder", "hash"]) == 0
    [restored] = stored_ids("index", standalone / "one.txt")
    assert f"{restored}: unchanged" in capsys.readouterr().out
    assert main(["remove", "missing", "--yes"]) == 1
    assert "meeting not found" in capsys.readouterr().err


def test_direct_reingest_rollback(standalone):
    assert main(["remove", "one", "--yes"]) == 0
    before = snapshot()
    source = standalone / "one.txt"
    source.write_text("")
    assert main(["ingest", str(source), "--embedder", "hash"]) == 1
    assert snapshot() == before


def test_standalone_legacy_without_path(standalone, capsys):
    source = standalone / "briefing.txt"
    source.write_text("Anna: previous briefing\n")
    assert main(["ingest", str(source), "--embedder", "hash"]) == 0
    forget_sources("index/layers.duckdb")
    assert main(["remove", "briefing", "--yes"]) == 0
    assert "stay out until you ingest one by name" in capsys.readouterr().out
    source.write_text("Anna: edited briefing\n")
    assert main(["ingest", str(standalone), "--embedder", "hash"]) == 0
    assert "briefing: removed" in capsys.readouterr().out
    assert len(snapshot()["meetings"]) == 2
    assert main(["ingest", str(source), "--embedder", "hash"]) == 0
    assert len(snapshot()["meetings"]) == 3


def test_selection_writer_busy(standalone, capsys):
    from mnv.build import build_lock

    before = snapshot()
    with build_lock(Path("index")):
        assert main(["remove", "one", "--yes"]) == 1
    assert "running" in capsys.readouterr().err
    assert snapshot() == before


@pytest.fixture
def managed(tmp_path, monkeypatch, capsys):
    import shutil

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {first: {}, second: {}}\n"
        "routing: {rules: [{folder: team/, collection: first}]}\n"
    )
    folder = Path("originals/team")
    folder.mkdir(parents=True)
    (folder / "one.txt").write_text("Anna: zanzibarquartz\n")
    (folder / "two.txt").write_text("Anna: other meeting\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    first = Path("index/first")
    second = Path("index/second")
    second.mkdir(exist_ok=True)
    shutil.copyfile(first / "layers.duckdb", second / "layers.duckdb")
    for directory in (first, second):
        (directory / ".translations").mkdir(exist_ok=True)
        (directory / ".translations" / ("a" * 64)).write_text("unrelated translation")
    capsys.readouterr()
    return [first, second]


@pytest.mark.parametrize("case", ["unchanged", "edited", "unchanged copy"])
def test_synced_ingest_keeps_removal_identity(managed, capsys, case):
    source = Path("originals/team/one.txt")
    if case == "edited":
        source.write_text("Anna: edited meeting\n")
    if case == "unchanged copy":
        Path("one.txt").write_bytes(source.read_bytes())
        source = Path("one.txt")
    assert main(["ingest", str(source), "--store", str(managed[0])]) == 0
    assert main(["remove", "one", "--yes"]) == 0, capsys.readouterr()
    # A copy at another path is another meeting, also with the same text.
    copies = stored_ids(managed[0], source) if case == "unchanged copy" else []
    assert len(copies) == (case == "unchanged copy")
    for directory, kept in zip(managed, (1 + len(copies), 1)):
        assert len(snapshot(directory)["meetings"]) == kept


def test_selection_managed(managed, capsys):
    assert main(["remove", "one", "--collection", "second", "--yes"]) == 0
    output = capsys.readouterr().out
    for directory in managed:
        assert str(directory) in output
        assert len(snapshot(directory)["meetings"]) == 1
    assert main(["remove", "one", "--collection", "second", "--yes"]) == 0


# Exit only this child. A normal exception would run the staging cleanup.
_INTERRUPT = """
import os
import sqlite3
import sys
from pathlib import Path
from mnv import build, manifest, remove, remove_cache
from mnv.cli import main

stage = sys.argv[1]
def stop(name):
    if stage == name:
        os._exit(73)

def after(module, function, label):
    original = getattr(module, function)
    def wrapped(*args, **kwargs):
        value = original(*args, **kwargs)
        stop(label)
        return value
    setattr(module, function, wrapped)

unlink = Path.unlink
def remove_file(path, *args, **kwargs):
    unlink(path, *args, **kwargs)
    if "enrich-cache" in path.parts:
        stop("enrichment")
    if "cache" in path.parts:
        stop("source")
    if ".translations" in path.parts:
        stop("translation-unlink")
Path.unlink = remove_file

class ManifestConnection(sqlite3.Connection):
    def execute(self, sql, *args, **kwargs):
        result = super().execute(sql, *args, **kwargs)
        if sql.startswith("DELETE FROM "):
            stop(sql.split()[2])
        if sql == "VACUUM":
            stop("vacuum")
        return result

    def executemany(self, sql, *args, **kwargs):
        result = super().executemany(sql, *args, **kwargs)
        if "removed_meetings" in sql:
            stop("records")
        return result

connect = sqlite3.connect
def open_database(*args, **kwargs):
    return connect(*args, factory=ManifestConnection, **kwargs)
sqlite3.connect = open_database

after(remove_cache, "cleanup", "translations")
after(manifest, "_checkpoint", "checkpoint")
after(manifest, "erase", "compaction")
after(remove, "_copy", "copy")
after(build, "_copy_store_access", "staged")
original = os.replace
def replace(src, dst):
    if str(dst).endswith("layers.duckdb"):
        stop("before")
        original(src, dst)
        if "second" in str(dst):
            stop("published")
        else:
            stop("between")
    else:
        original(src, dst)
os.replace = replace
sys.exit(main(sys.argv[2:]))
"""


@pytest.mark.parametrize("stage", [
    "enrichment", "translations", "translation-unlink", "source", "files", "drive_file_provenance",
    "routing", "person_decisions", "duplicate_pairs", "classify_scores", "records",
    "checkpoint", "vacuum", "compaction", "copy",
    "staged", "before", "between", "published",
])
def test_interruption_retry(managed, stage, capsys):
    import subprocess
    import sys

    command = ["remove", "one", "--collection", "second", "--yes"]
    for directory in managed:
        (directory / ".translations" / ("a" * 64)).write_text("zanzibarquartz")
    cache = Path(".mnv/enrich-cache")
    cache.mkdir(exist_ok=True)
    (cache / ("a" * 64 + ".json")).write_text("zanzibarquartz")
    before = [snapshot(directory) for directory in managed]
    source = Path("originals/team/one.txt")
    original = source.read_bytes()
    result = subprocess.run(
        ["nice", "-n", "10", sys.executable, "-c", _INTERRUPT, stage, *command],
        capture_output=True, check=False,
    )
    assert result.returncode == 73, result.stderr
    interrupted = [snapshot(directory) for directory in managed]
    assert main(command) == 0, capsys.readouterr()
    after = [snapshot(directory) for directory in managed]
    if stage == "between":
        assert interrupted == [after[0], before[1]]
    if stage == "published":
        assert interrupted == after
    for old, current, new in zip(before, interrupted, after, strict=True):
        assert current == old or current == new
        assert len(new["meetings"]) == 1
        assert "zanzibarquartz" not in repr(new)
    for folder in (Path("index"), Path(".mnv")):
        assert not any(b"zanzibarquartz" in p.read_bytes() for p in folder.rglob("*") if p.is_file())
    assert source.read_bytes() == original


def test_standalone_interruption_retry(standalone):
    import subprocess
    import sys

    command = ["remove", "one", "--store", "index", "--yes"]
    before = snapshot()
    result = subprocess.run(
        ["nice", "-n", "10", sys.executable, "-c", _INTERRUPT, "before", *command],
        capture_output=True, check=False,
    )
    assert result.returncode == 73, result.stderr
    assert snapshot() == before
    assert main(command) == 0
    assert len(snapshot()["meetings"]) == 1
    assert not list(Path("index").glob(".layers-staging*"))


def test_single_store_preview_and_scope(managed, capsys):
    first, second = managed
    shared = Path("index/.translations")
    shared.mkdir(exist_ok=True)
    unrelated = shared / ("B" * 64)
    unrelated.write_text("unrelated translation")
    local = first / ".translations" / ("a" * 64)
    other = second / ".translations" / ("a" * 64)
    legacy = Path("index/index.json")
    legacy.write_text('{"version":1,"params":{},"meetings":[],"chunks":[],"postings":{}}')
    before = {p: p.read_bytes() for p in Path(".").rglob("*") if p.is_file()}
    surviving = snapshot(second)
    command = ["remove", "one", "--store", str(first)]
    assert main(command) == 1
    preview = capsys.readouterr().out
    for path in (first, local, unrelated, second, Path(".mnv/manifest.sqlite")):
        assert str(path) in preview
    assert "original" in preview.lower()
    assert before == {p: p.read_bytes() for p in Path(".").rglob("*") if p.is_file()}
    assert main([*command, "--yes"]) == 0
    output = capsys.readouterr().out
    assert str(second) in output and "manifest" in output
    assert "mnv remove one" in output
    assert not local.exists() and not unrelated.exists()
    assert legacy.read_bytes() == before[legacy]
    assert other.read_bytes() == before[other]
    assert snapshot(second) == surviving
    for path, contents in before.items():
        if path.is_relative_to(".mnv") or path.is_relative_to("originals"):
            assert path.read_bytes() == contents
        if path.is_relative_to(".mnv/cache") and b"zanzibarquartz" in contents:
            assert str(path) in output
    assert "zanzibarquartz" not in repr(snapshot(first))
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert "removed" in capsys.readouterr().out
    assert "zanzibarquartz" not in repr(snapshot(first))
    assert main(["remove", "one", "--yes"]) == 0
    assert not legacy.exists()
    for directory in managed:
        assert "zanzibarquartz" not in repr(snapshot(directory))
    for folder in (Path(".mnv"), Path("index")):
        assert not any(b"zanzibarquartz" in p.read_bytes() for p in folder.rglob("*") if p.is_file())


def test_single_store_external(managed, capsys):
    external = Path("external")
    source = Path("originals/team/one.txt")
    assert main(["ingest", str(source), "--store", str(external)]) == 0
    capsys.readouterr()
    before = [snapshot(directory) for directory in managed]
    assert main(["remove", "one", "--store", str(external), "--yes"]) == 0
    output = capsys.readouterr().out
    assert all(str(directory) in output for directory in managed)
    assert "mnv remove one" in output
    assert [snapshot(directory) for directory in managed] == before
    assert not snapshot(external)["meetings"]
    assert main(["ingest", str(source.parent), "--store", str(external)]) == 0
    assert "one: removed" in capsys.readouterr().out
    assert main(["ingest", str(source), "--store", str(external)]) == 0
    assert "zanzibarquartz" in repr(snapshot(external))


def test_local_removal_survives_build(managed, capsys):
    first, second = managed
    assert main(["remove", "two", "--store", str(first), "--yes"]) == 0
    assert len(snapshot(second)["meetings"]) == 2
    source = Path("originals/team/two.txt")
    source.write_text("Anna: revised agenda\n")
    assert main(["sync"]) == 0
    capsys.readouterr()
    assert main(["build"]) == 0
    assert "removed" in capsys.readouterr().out
    assert len(snapshot(first)["meetings"]) == 1
    assert main(["ingest", str(source.parent), "--store", str(first)]) == 0
    assert "two: removed" in capsys.readouterr().out
    assert len(snapshot(first)["meetings"]) == 1
    assert main(["ingest", str(source), "--store", str(first)]) == 0
    assert main(["build"]) == 0
    assert len(snapshot(first)["meetings"]) == 2


@pytest.mark.parametrize("selector", [[], ["--collection", "first"]])
@pytest.mark.parametrize("retry", [False, True])
def test_replacement_with_live_manifest(managed, capsys, selector, retry):
    first, second = managed
    original = snapshot(second)
    if not selector:
        (second / "layers.duckdb").unlink()
    copy = Path("interviews/two.txt")
    copy.parent.mkdir()
    copy.write_text("Anna: unique citrus interview\n")
    assert main(["ingest", str(copy), "--store", str(first)]) == 0
    assert "unique citrus" in repr(snapshot(first))
    [target] = stored_ids(first, copy)
    assert target != "two"
    assert main(["remove", target, *selector, "--yes"]) == 0
    if retry:
        assert main(["remove", target, *selector, "--yes"]) == 0, capsys.readouterr()
    assert len(snapshot(first)["meetings"]) == 2
    assert "unique citrus" not in repr(snapshot(first))
    if selector:
        assert snapshot(second) == original
    capsys.readouterr()
    assert main(["ingest", str(copy.parent), "--store", str(first)]) == 0
    assert "two: removed" in capsys.readouterr().out
    assert main(["build"]) == 0
    assert len(snapshot(first)["meetings"]) == 2
    assert "other meeting" in repr(snapshot(first)["utterances"])


# Each row runs with all three selectors, before and after a local removal.
# The record + same case models interruption between manifest cleanup and publication.
# A file at another path has its own ID, so its removal never takes the original.
SELECTION_RULES = [
    # Manifest, source
    ("active", "same"), ("active", "different"),
    ("record", "same"), ("record", "different"),
    ("neither", "same"), ("neither", "different"),
]


@pytest.mark.parametrize("state,relation", SELECTION_RULES)
@pytest.mark.parametrize("selector", [[], ["--collection", "eng"], ["--store", "index/eng"]])
@pytest.mark.parametrize("prior", [False, True], ids=["first", "restored"])
def test_live_source_selection(tmp_path, monkeypatch, capsys, state, relation, selector, prior):
    from mnv import manifest
    from mnv.config import load_config

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: team/, collection: eng}]}\n"
    )
    store = Path("index/eng")
    folder = Path("originals/team")
    folder.mkdir(parents=True)
    (folder / "survivor.txt").write_text("Anna: independent discussion\n")
    original = (folder if state != "neither" else Path("outside")) / "briefing.txt"
    original.parent.mkdir(exist_ok=True)
    original.write_text("Anna: quarterly planning\n")
    copy = Path("else/briefing.txt")
    copy.parent.mkdir()
    copy.write_text("Anna: zanzibarquartz\n")
    live = original if relation == "same" else copy
    local = ["--store", str(store)]
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    if state == "neither":
        assert main(["ingest", str(original), *local]) == 0
    if relation == "different" or prior:
        assert main(["ingest", str(live), *local]) == 0
    if prior:
        [target] = stored_ids(store, live)
        assert main(["remove", target, *local, "--yes"]) == 0
        assert main(["ingest", str(live), *local]) == 0
    [target] = stored_ids(store, live)
    assert (target == "briefing") == (relation == "same")
    kept = relation == "different"
    config = load_config()
    from mnv.removal_ids import file_key

    def live_digest():
        with closing(manifest.open_manifest(config.data_dir)) as conn:
            row = conn.execute(
                "SELECT source, source_file_id FROM files WHERE meeting_id = 'briefing'"
            ).fetchone()
            return file_key(config, *row) if row else None

    digest = live_digest()
    assert (digest is None) == (state == "neither")
    if state == "record":
        manifest.erase(config, {digest: "briefing"})
    before = snapshot(store)
    assert len(before["meetings"]) == 2 + kept
    assert live.read_text().split(": ")[1].strip() in repr(before["utterances"])
    assert main(["remove", target, *selector, "--yes"]) == 0, capsys.readouterr()
    after = snapshot(store)
    assert len(after["meetings"]) == 1 + kept
    assert "independent discussion" in repr(after["utterances"])
    assert "zanzibarquartz" not in repr(after)
    assert ("quarterly planning" in repr(after)) == kept
    assert original.read_text() == "Anna: quarterly planning\n"
    assert copy.read_text() == "Anna: zanzibarquartz\n"
    if selector == local or kept:
        assert live_digest() == (None if state == "record" else digest)
    assert main(["ingest", str(live.parent), *local]) == 0
    assert "briefing: removed" in capsys.readouterr().out
    assert main(["build"]) == 0
    rebuilt = repr(snapshot(store)["utterances"])
    assert "independent discussion" in rebuilt
    assert ("quarterly planning" in rebuilt) == kept
    assert "zanzibarquartz" not in rebuilt


def test_reused_id_removes_current_copy(managed, capsys):
    first = managed[0]
    assert main(["remove", "two", "--yes"]) == 0
    copy = Path("elsewhere/two.txt")
    copy.parent.mkdir()
    copy.write_text("Anna: separate interview\n")
    assert main(["ingest", str(copy), "--store", str(first)]) == 0
    assert main(["remove", "two", "--yes"]) == 0
    assert len(snapshot(first)["meetings"]) == 1
    for folder in (copy.parent, Path("originals/team")):
        capsys.readouterr()
        assert main(["ingest", str(folder), "--store", str(first)]) == 0
        assert "two: removed" in capsys.readouterr().out
        assert len(snapshot(first)["meetings"]) == 1


def test_remove_again_after_named_restore(managed, capsys):
    first = managed[0]
    command = ["remove", "two", "--yes"]
    assert main(command) == 0
    source = Path("originals/team/two.txt")
    source.write_text("Anna: revised transcript\n")
    assert main(["ingest", str(source), "--store", str(first)]) == 0
    assert main(command) == 0
    for operation in ("sync", "build"):
        capsys.readouterr()
        assert main([operation]) == 0
        assert "removed" in capsys.readouterr().out
    assert len(snapshot(first)["meetings"]) == 1


def test_original_in_translation_folder(standalone, capsys):
    source = Path("index/.translations/interview.txt")
    source.parent.mkdir(exist_ok=True)
    source.write_text("Anna: irreplaceable recording\n")
    original = source.read_bytes()
    capsys.readouterr()
    assert main(["ingest", str(source), "--embedder", "hash"]) == 1
    assert capsys.readouterr().err == "this folder belongs to mnv; move the file elsewhere\n"
    assert main(["remove", "one", "--yes"]) == 0
    assert str(source) in capsys.readouterr().out
    assert source.read_bytes() == original
    assert "irreplaceable" not in repr(snapshot())
    orphan = source.parent / "leftover.txt"
    orphan.write_text("preserve this file")
    assert main(["remove", "two", "--yes"]) == 0
    assert source.read_bytes() == original
    assert orphan.read_text() == "preserve this file"
    assert str(orphan) in capsys.readouterr().out


def test_original_in_enrichment_folder(managed, capsys):
    source = Path(".mnv/enrich-cache/briefing.txt")
    source.parent.mkdir(exist_ok=True)
    source.write_text("Anna: a source in the cache folder\n")
    original = source.read_bytes()
    assert main(["ingest", str(source), "--store", str(managed[0])]) == 1
    assert capsys.readouterr().err == "this folder belongs to mnv; move the file elsewhere\n"
    assert main(["remove", "one", "--yes"]) == 0
    assert str(source) in capsys.readouterr().out
    assert source.read_bytes() == original
    assert "briefing" not in repr(snapshot(managed[0]))


# Each cell gives the expected stored state for sync/build, folder ingest and
# named ingest, respectively. Exercise both the first and the second removal.
# The second removal has a known path after a named restore of a legacy row.
RETURN_RULES = {
    # Origin              File             First removal     After restore
    ("synced",            "same"):         ("NNY",           "NNY"),
    ("synced",            "edited"):       ("NNY",           "NNY"),
    ("synced",            "other-folder"): ("YYY",           "YYY"),
    ("synced",            "renamed-copy"): ("YYY",           "YYY"),
    ("direct",            "same"):         ("NNY",           "NNY"),
    ("direct",            "edited"):       ("NNY",           "NNY"),
    ("direct",            "other-folder"): ("YYY",           "YYY"),
    ("direct",            "renamed-copy"): ("YYY",           "YYY"),
    ("unknown",           "same"):         ("NNY",           "NNY"),
    ("unknown",           "edited"):       ("NNY",           "NNY"),
    # Sync assigns the second file a distinct ID. Folder ingest uses its stem.
    ("unknown",           "other-folder"): ("YNY",           "YYY"),
    ("unknown",           "renamed-copy"): ("YYY",           "YYY"),
}


@pytest.mark.parametrize("origin,variant", RETURN_RULES)
@pytest.mark.parametrize("operation", ["build", "folder", "named"])
@pytest.mark.parametrize("restored", [False, True], ids=["first", "second"])
def test_return_rule(tmp_path, monkeypatch, capsys, origin, variant, operation, restored):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: team/, collection: eng}]}\n"
    )
    store = Path("index/eng")
    source = Path("originals/team/briefing.txt")
    source.parent.mkdir(parents=True)
    source.write_text("Anna: quarterly planning\n")

    def ingest(path):
        assert main(["ingest", str(path), "--store", str(store)]) == 0, capsys.readouterr()

    if origin == "synced":
        assert main(["sync"]) == 0
        assert main(["build"]) == 0
    else:
        ingest(source)
        if origin == "unknown":
            forget_sources(str(store / "layers.duckdb"))
    command = ["remove", "briefing", "--yes"]
    assert main(command) == 0, capsys.readouterr()
    if restored:
        ingest(source)
        assert main(command) == 0, capsys.readouterr()
    assert not snapshot(store)["meetings"]
    candidate = source
    if variant == "edited":
        source.write_text("Anna: updated quarterly planning\n")
    elif variant == "other-folder":
        candidate = source.parent / "different" / source.name
        candidate.parent.mkdir()
        candidate.write_text("Anna: a different meeting\n")
    elif variant == "renamed-copy":
        candidate = source.with_name("copy.txt")
        candidate.write_bytes(source.read_bytes())

    capsys.readouterr()
    if operation == "build":
        assert main(["sync"]) == 0
        assert main(["build"]) == 0
    else:
        ingest(candidate.parent if operation == "folder" else candidate)
    output = capsys.readouterr().out
    expected = RETURN_RULES[origin, variant][restored][["build", "folder", "named"].index(operation)]
    rows = snapshot(store)["meetings"]
    assert len(rows) == (expected == "Y"), output
    if expected == "N":
        assert "removed" in output
    else:
        assert candidate.read_text().strip().split(": ")[1] in repr(snapshot(store)["utterances"])
    if operation == "build" and variant == "other-folder":
        assert rows[0][0] != source.stem
    if operation == "named" and candidate == source:
        assert not snapshot(store).get("removed_meetings")


def test_restore_after_sync_of_direct_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: team/, collection: eng}]}\n"
    )
    source = Path("originals/team/agenda.txt")
    source.parent.mkdir(parents=True)
    source.write_text("Anna: current agenda\n")
    ingest = ["ingest", str(source), "--store", "index/eng"]
    for command in (ingest, ["remove", "agenda", "--yes"], ["sync"], ["build"], ingest, ["build"]):
        assert main(command) == 0, capsys.readouterr()
    assert len(snapshot(Path("index/eng"))["meetings"]) == 1


def test_unchanged_legacy_ingest_records_path(standalone, capsys):
    forget_sources("index/layers.duckdb")
    source = standalone / "two.txt"
    assert main(["ingest", str(source), "--embedder", "hash"]) == 0
    assert "unchanged" in capsys.readouterr().out
    assert main(["remove", "two", "--yes"]) == 0
    copy = Path("another/two.txt")
    copy.parent.mkdir()
    copy.write_bytes(source.read_bytes())
    assert main(["ingest", str(copy.parent), "--embedder", "hash"]) == 0
    assert len(snapshot()["meetings"]) == 2


@pytest.mark.parametrize("build", [False, True])
def test_restored_synced_source_with_different_id(managed, capsys, build):
    source = Path("originals/team/Agenda.txt")
    source.write_text("Anna: distinctiveagenda\n")
    for command in (["sync"], ["build"], ["remove", "agenda", "--yes"],
                    ["ingest", str(source), "--store", str(managed[0])], ["sync"]):
        assert main(command) == 0, capsys.readouterr().out
    if build:
        assert main(["build"]) == 0
        assert main(["ingest", str(source), "--store", str(managed[1])]) == 0
    meeting_id = "agenda" if build else "Agenda"
    assert main(["remove", meeting_id, "--yes"]) == 0, capsys.readouterr().out
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    for directory in managed:
        assert "distinctiveagenda" not in repr(snapshot(directory))
    for file in Path(".mnv").rglob("*"):
        if file.is_file():
            assert b"distinctiveagenda" not in file.read_bytes()


def test_direct_source_synced_before_removal(managed):
    source = Path("originals/team/briefing.txt")
    source.write_text("Anna: confidential briefing\n")
    assert main(["ingest", str(source), "--store", str(managed[0])]) == 0
    assert main(["sync"]) == 0
    assert main(["remove", "briefing", "--yes"]) == 0
    assert "confidential briefing" not in repr(snapshot(managed[0]))


# Reused IDs: each row runs with the default, collection and explicit store selectors.
# A local removal leaves the manifest intact. A managed removal follows the source.
RETRY_RULES = {
    # Stem, second source, restore by name: the original stays
    ("briefing", "else", False): True,
    ("briefing", "sub", True): False,
    ("agenda", "else", True): True,
    ("agenda", "sub", True): False,
    ("minutes", "sub", True): True,
    ("review", "sub", True): False,
}


@pytest.mark.parametrize("stem,location,restore", RETRY_RULES)
@pytest.mark.parametrize("selector", [[], ["--collection", "eng"], ["--store", "index/eng"]])
def test_reused_id_retry(tmp_path, monkeypatch, capsys, stem, location, restore, selector):
    from mnv import manifest
    from mnv.config import load_config

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: team/, collection: eng}]}\n"
    )
    folder = Path("originals/team")
    folder.mkdir(parents=True)
    original = folder / f"{stem}.txt"
    original.write_text("Anna: quarterly planning\n")
    (folder / "survivor.txt").write_text("Anna: independent discussion\n")
    other = (folder / "sub" if location == "sub" else Path("else")) / original.name
    other.parent.mkdir()
    if location == "else":
        other.write_text("Anna: zanzibarquartz\n")
    store = Path("index/eng")
    config = load_config()

    def run(*args):
        assert main(list(args)) == 0, capsys.readouterr()
        return capsys.readouterr().out

    def remove(name, options):
        run("remove", name, *options, "--yes")

    def cached_sources():
        with closing(manifest.open_manifest(config.data_dir)) as conn:
            return {
                row["meeting_id"]: (row["source_file_id"], (config.data_dir / row["cache_path"]).read_bytes())
                for row in conn.execute("SELECT * FROM files")
            }

    if location == "sub":
        run("sync")
        run("build")
        other.write_text("Anna: zanzibarquartz\n")
    run("sync")
    run("build")
    before = cached_sources()
    if location == "sub":
        alias = next(name for name in before if name.startswith(stem + "-"))
        if stem == "briefing":
            assert alias == "briefing-00367e8e"
        if stem != "minutes":
            remove(stem, [])
            del before[stem]
        remove(alias, [])
        del before[alias]
        if stem == "review":
            with closing(manifest.open_manifest(config.data_dir)) as conn:
                conn.executescript("""
                    ALTER TABLE removed_meetings RENAME TO current_removals;
                    CREATE TABLE removed_meetings (source_digest BLOB PRIMARY KEY NOT NULL,
                                                   id_digest BLOB UNIQUE NOT NULL);
                    INSERT INTO removed_meetings SELECT * FROM current_removals;
                    DROP TABLE current_removals;
                """)
    local = ["--store", str(store)]
    run("ingest", str(other), *local)
    [target] = stored_ids(store, other)
    if restore and location == "else":
        remove(target, local)
        run("ingest", str(other), *local)
        assert stored_ids(store, other) == [target]
    assert (target != stem) == RETRY_RULES[stem, location, restore]
    assert "zanzibarquartz" in repr(snapshot(store)["utterances"])
    for _ in range(2):
        remove(target, selector)
        assert cached_sources() == before
        assert "zanzibarquartz" not in repr(snapshot(store))
    assert "removed" in run("ingest", str(other.parent), *local)
    if location == "sub" and stem != "minutes":
        assert "removed" in run("ingest", str(folder), *local)
    output = run("sync")
    assert ("removed" in output) == (location == "sub" and (stem != "minutes" or selector != local))
    # Explicit removal leaves sync global. The restored source can be cached
    # again, but the local store must still exclude it under any assigned ID.
    if location == "sub" and selector == local:
        assert "new" in output
        assert len(cached_sources()) == len(before) + 1
        assert all(cached_sources()[key] == value for key, value in before.items())
    else:
        assert cached_sources() == before
    run("build")
    rows = repr(snapshot(store)["utterances"])
    assert "independent discussion" in rows
    assert "zanzibarquartz" not in rows
    assert ("quarterly planning" in rows) == RETRY_RULES[stem, location, restore]


@pytest.mark.parametrize("selector", [[], ["--collection", "first"]])
def test_same_id_in_direct_and_configured_stores(managed, capsys, selector):
    source = Path("outside/one.txt")
    source.parent.mkdir()
    source.write_text("Anna: independent archive\n")
    assert main(["ingest", str(source)]) == 0
    direct = snapshot()
    assert main(["remove", "one", *selector, "--yes"]) == 0
    output = capsys.readouterr().out
    assert "index/layers.duckdb" in output
    for directory in managed:
        assert "zanzibarquartz" not in repr(snapshot(directory))
    if selector:
        assert snapshot() == direct
    else:
        assert not snapshot()["meetings"]
    assert source.read_text() == "Anna: independent archive\n"


def test_unknown_collection_origin(managed, capsys):
    first, second = managed
    forget_sources(str(first / "layers.duckdb"))
    before = snapshot(second)
    manifest = Path(".mnv/manifest.sqlite")
    original = manifest.read_bytes()
    assert main(["remove", "one", "--collection", "first", "--yes"]) == 0
    output = capsys.readouterr().out
    assert "mnv remove one" in output
    assert str(second) in output and str(manifest) in output
    assert manifest.read_bytes() == original
    assert snapshot(second) == before
    assert "zanzibarquartz" not in repr(snapshot(first))
    assert main(["build"]) == 0
    assert "removed" in capsys.readouterr().out
    assert "zanzibarquartz" not in repr(snapshot(first))
    assert main(["remove", "one", "--yes"]) == 0
    assert "zanzibarquartz" not in repr(snapshot(second))


@pytest.mark.parametrize("case", ["global", "local", "local-alias", "overlap"])
def test_interrupted_alias_removal(managed, monkeypatch, capsys, case):
    import os
    import shutil

    first, second = managed
    other = Path("originals/team/sub/one.txt")
    other.parent.mkdir()
    other.write_text("Anna: amberpeak\n")
    direct = None
    if case != "global":
        # A direct ingest before the build gives the file a second ID in this store.
        assert main(["ingest", str(other), "--store", str(first)]) == 0
        [direct] = stored_ids(first, other)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    [alias] = [name for name in stored_ids(first, other) if name != direct]
    if case == "overlap":
        shutil.copyfile(first / "layers.duckdb", second / "layers.duckdb")
        alias = direct
    elif case in ("local", "local-alias"):
        capsys.readouterr()
        command = ["remove", alias if case == "local-alias" else direct, "--store", str(first), "--yes"]
        assert main(command) == 0
        assert "amberpeak" not in repr(snapshot(first))
        assert f"{alias} stays in .mnv/manifest.sqlite" in capsys.readouterr().out
        assert main(command) == 0
        return
    else:
        assert main(["ingest", str(other), "--store", str(second)]) == 0
    replace = os.replace

    def interrupt(src, dst):
        if Path(dst).resolve() == (second / "layers.duckdb").resolve():
            raise OSError("interrupted")
        replace(src, dst)

    command = ["remove", alias, "--yes"]
    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", interrupt)
        assert main(command) == 1
    assert main(command) == 0
    for root in managed:
        assert "amberpeak" not in repr(snapshot(root))
        assert b"amberpeak" not in (root / "layers.duckdb").read_bytes()


@pytest.mark.parametrize("location", ["store", "manifest"])
def test_readback_detects_unpublished_rows(managed, monkeypatch, capsys, location):
    import os

    from mnv import manifest

    replace = os.replace

    def skip_store(src, dst):
        if Path(dst).name != "layers.duckdb":
            replace(src, dst)

    capsys.readouterr()
    with monkeypatch.context() as patch:
        if location == "store":
            patch.setattr(os, "replace", skip_store)
        else:
            patch.setattr(manifest, "erase", lambda *args: None)
        assert main(["remove", "one", "--yes"]) == 1
    output = capsys.readouterr()
    assert "one" in output.err
    assert ("index/" if location == "store" else "manifest.sqlite") in output.err
    assert main(["remove", "one", "--yes"]) == 0
    for directory in managed:
        assert "zanzibarquartz" not in repr(snapshot(directory))
    assert b"zanzibarquartz" not in Path(".mnv/manifest.sqlite").read_bytes()



def test_readback_detects_orphan_utterances(standalone, monkeypatch, capsys):
    from mnv import remove

    copy = remove._copy

    def keep_utterances(conn, *args):
        checks = copy(conn, *args)
        conn.execute("INSERT INTO utterances SELECT * FROM old.utterances WHERE meeting_id = 'one'")
        return checks

    monkeypatch.setattr(remove, "_copy", keep_utterances)
    assert main(["remove", "one", "--yes"]) == 1
    assert "utterances" in capsys.readouterr().err
    monkeypatch.setattr(remove, "_copy", copy)
    assert main(["remove", "one", "--yes"]) == 0
    assert "zanzibarquartz" not in repr(snapshot())


@pytest.mark.parametrize("meeting", ["Agenda", "agenda"])
@pytest.mark.parametrize("local_first", [False, True], ids=["initial", "after-local"])
@pytest.mark.parametrize("selector", [[], ["--collection", "eng"], ["--store", "index/eng"]],
                         ids=["all", "collection", "store"])
def test_agenda_removal_table(tmp_path, monkeypatch, capsys, meeting, local_first, selector):
    from mnv import manifest
    from mnv.config import load_config
    from mnv.removal_ids import id_key, path_key

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}, other: {}}\n"
        "routing: {rules: [{folder: team/, collection: eng}]}\n"
    )
    source = Path("originals/team/Agenda.txt")
    source.parent.mkdir(parents=True)
    original = b"Anna: distinctiveagenda\n"
    source.write_bytes(original)
    config = load_config()
    root = Path("index/eng")
    local = ["--store", str(root)]
    pair = {(path_key(source), id_key(name)) for name in ("Agenda", "agenda")}

    def run(*args):
        assert main(list(args)) == 0, capsys.readouterr()
        return capsys.readouterr().out

    def check(retained):
        assert source.read_bytes() == original
        assert set(manifest.files(config)) == ({"agenda"} if retained else set())
        assert cache.exists() == retained
        if retained:
            assert cache.read_bytes() == original
        else:
            with closing(manifest.open_manifest(config.data_dir)) as conn:
                assert pair <= {tuple(row) for row in conn.execute("SELECT * FROM removed_meetings")}
            assert not any(b"distinctiveagenda" in p.read_bytes() for p in Path(".mnv").rglob("*") if p.is_file())
        for db in Path("index").rglob("layers.duckdb"):
            tables = snapshot(db.parent)
            assert "distinctiveagenda" not in repr(tables)
            assert b"distinctiveagenda" not in db.read_bytes()
        assert pair <= {row[:2] for row in snapshot(root)["removed_meetings"]}

    run("sync")
    cache = config.data_dir / manifest.files(config)["agenda"]["cache_path"]
    # A file that a store knows keeps its ID, so the second ID comes from the build.
    run("ingest", str(source), *local)
    run("build")
    assert {row[0] for row in snapshot(root)["meetings"]} == {"Agenda", "agenda"}
    if local_first:
        run("remove", meeting, *local, "--yes")
        run("sync")
        run("build")
        check(True)
    for attempt in range(2):
        output = run("remove", meeting, *selector, "--yes")
        if attempt:
            assert "already removed" in output
        check(selector == local)
    run("sync")
    run("build")
    check(selector == local)


@pytest.mark.parametrize("meeting", ["Agenda", "agenda"])
@pytest.mark.parametrize("selector", [[], ["--collection", "eng"], ["--store", "index/eng"]],
                         ids=["all", "collection", "store"])
def test_added_file_removal_table(tmp_path, monkeypatch, capsys, meeting, selector):
    """One file through `mnv add` and direct ingest is one source under two IDs."""
    from mnv import manifest
    from mnv.config import load_config

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: originals}}\n"
        "collections: {eng: {}, other: {}}\n"
        "routing: {rules: [{source: upload, collection: eng}]}\n"
    )
    Path("originals").mkdir()
    source = Path("notes/Agenda.txt")
    source.parent.mkdir()
    original = b"Anna: distinctiveagenda\n"
    source.write_bytes(original)
    config = load_config()
    local = ["--store", "index/eng"]

    def run(*args):
        assert main(list(args)) == 0, capsys.readouterr()
        return capsys.readouterr().out

    def check():
        """The selected scope holds nothing; outside it only `--store` leaves copies."""
        assert source.read_bytes() == original
        assert not snapshot(Path("index/eng"))["meetings"]
        retained = selector == local
        assert set(manifest.files(config)) == ({"agenda"} if retained else set())
        for path in [*Path("index").rglob("*"), *Path(".mnv").rglob("*")]:
            if path.is_file() and not (retained and path.is_relative_to(".mnv")):
                assert b"distinctiveagenda" not in path.read_bytes(), path

    run("add", str(source))
    run("ingest", str(source), *local)
    run("build")
    assert {row[0] for row in snapshot(Path("index/eng"))["meetings"]} == {"Agenda", "agenda"}
    for attempt in range(2):
        output = run("remove", meeting, *selector, "--yes")
        assert ("already removed" in output) == bool(attempt)
        check()
        run("sync")
        check()
        assert "removed: 1 meeting stays out" in run("build")
        check()
        assert "Agenda: removed" in run("ingest", str(source.parent), *local)
        check()
    if selector != local:
        assert "Agenda: removed" in run("ingest", str(source.parent), "--store", "index/other")
        check()
    # Naming the file restores it, in the manifest and in the store.
    run("add", str(source))
    run("build")
    assert {row[0] for row in snapshot(Path("index/eng"))["meetings"]} == {"agenda"}
    assert not snapshot(Path("index/eng"))["removed_meetings"]
    with closing(manifest.open_manifest(config.data_dir)) as conn:
        assert not conn.execute("SELECT * FROM removed_meetings").fetchall()
    assert "agenda: unchanged" in run("ingest", str(source.parent), *local)
    assert {row[0] for row in snapshot(Path("index/eng"))["meetings"]} == {"agenda"}


@pytest.mark.parametrize("selector", [[], ["--collection", "eng"]], ids=["all", "collection"])
def test_direct_source_stays_out_of_every_store(tmp_path, monkeypatch, capsys, selector):
    """A removal without `--store` covers every known store, also for a file never synced."""
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\nlanguage: {mode: multilingual}\ncollections: {eng: {}, other: {}}\n"
    )
    source = Path("notes/Agenda.txt")
    source.parent.mkdir()
    source.write_text("Anna: distinctiveagenda\n")
    assert main(["ingest", str(source), "--store", "index/eng"]) == 0
    assert main(["remove", "Agenda", *selector, "--yes"]) == 0
    capsys.readouterr()
    assert main(["ingest", str(source.parent), "--store", "index/other"]) == 0
    assert "Agenda: removed" in capsys.readouterr().out
    assert not Path("index/other/layers.duckdb").exists()
    assert main(["ingest", str(source), "--store", "index/other"]) == 0
    assert len(snapshot(Path("index/other"))["meetings"]) == 1


def test_link_is_a_second_source(tmp_path, monkeypatch, capsys):
    """A link has its own path, so its removal leaves the file it points at."""
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\nlanguage: {mode: multilingual}\ncollections: {eng: {}}\n"
        "routing: {rules: [{source: upload, collection: eng}]}\n"
    )
    Path("notes").mkdir()
    Path("notes/plan.txt").write_text("Anna: distinctiveagenda\n")
    Path("notes/link.txt").symlink_to("plan.txt")
    Path("alias").symlink_to("notes", target_is_directory=True)
    assert main(["add", "alias/plan.txt"]) == 0
    assert main(["add", "notes/link.txt"]) == 0
    assert main(["build"]) == 0
    assert main(["remove", "link", "--yes"]) == 0
    capsys.readouterr()
    assert main(["ingest", "alias", "--store", "index/eng"]) == 0
    output = capsys.readouterr().out
    assert "link: removed" in output
    assert "plan: unchanged" in output
    assert [row[0] for row in snapshot(Path("index/eng"))["meetings"]] == ["plan"]


def test_add_names_a_busy_store_and_can_be_repeated(tmp_path, monkeypatch, capsys):
    from mnv.build import build_lock

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\nlanguage: {mode: multilingual}\ncollections: {eng: {}}\n"
        "routing: {rules: [{source: upload, collection: eng}]}\n"
    )
    for name in ("plan", "other"):
        Path(f"{name}.txt").write_text(f"Anna: the {name} text\n")
    for command in (["add", "plan.txt"], ["build"], ["remove", "plan", "--store", "index/eng", "--yes"]):
        assert main(command) == 0
    capsys.readouterr()
    with build_lock(Path("index"), standalone=True):
        # Only a file that a store keeps out has to wait for that store.
        assert main(["add", "other.txt"]) == 0
        assert main(["add", "plan.txt"]) == 1
    assert "a build is running" in capsys.readouterr().err
    assert main(["add", "plan.txt"]) == 0
    assert main(["build"]) == 0
    assert {row[0] for row in snapshot(Path("index/eng"))["meetings"]} == {"plan", "other"}
