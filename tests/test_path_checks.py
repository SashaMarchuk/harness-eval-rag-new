"""SEC-003 derived paths. Install the audit hook only in a disposable child."""

import io
import os
import subprocess
import sys
import unicodedata
import zipfile
from contextlib import closing, contextmanager
from pathlib import Path

import docx
import pytest

from mnv import gdrive
from mnv.audit import audit_change
from mnv.build import LOCK_FILE, build, staged_store
from mnv.catalog import open_catalog
from mnv.config import ConfigError, load_config
from mnv.docx_text import docx_lines
from mnv.find import open_find_store, resolve_stores
from mnv.manifest import MANIFEST_FILE, ManifestError, open_manifest
from mnv.path_checks import PathError, source_path
from mnv.role_chat import replay
from mnv.routing import route_manifest
from mnv.sources import cache_name, record_entry, sync
from mnv.store import StoreError, ingest, open_store_reader, store_file

FORMS = {
    "parent": "../outside.txt",
    "absolute": None,
    "drive": r"C:\outside.txt",
    "drive-relative": "C:outside.txt",
    "unc": r"\\host\share\outside.txt",
    "mixed": r"one/..\outside.txt",
    "encoded": "%2e%2e%2foutside.txt",
}
CONTENT = b"Speaker: Synthetic example.\n"
# Windows has no os.O_ACCMODE.
ACCESS_MODE = os.O_RDONLY | os.O_WRONLY | os.O_RDWR


@contextmanager
def audit(outside):
    events = []
    root = outside.resolve()

    def hook(event, args):
        if (
            event == "open"
            and not isinstance(args[0], int)
            and Path(os.fsdecode(args[0])).resolve().is_relative_to(root)
        ):
            events.append(args)

    sys.addaudithook(hook)
    try:
        yield events
    finally:
        assert not events, events


def config():
    path = Path("mnv.yaml")
    path.write_text(
        "sources:\n  team: {type: folder, path: input}\n"
        "collections:\n  eng: {}\n"
        "routing:\n  rules:\n    - source: team\n      collection: eng\n"
    )
    return load_config(path)


def error_count(result):
    return len(result.errors) + sum(line.startswith("error\t") for line in result.lines)


def manifest_case(outside):
    cfg = config()
    file = Path("input/nested/call.txt")
    file.parent.mkdir(parents=True)
    file.write_bytes(CONTENT)
    assert not sync(cfg).failed
    with closing(open_manifest(cfg.data_dir)) as conn:
        row = conn.execute("SELECT * FROM files").fetchone()
        assert row["source_file_id"] == "nested/call.txt"
        cache = cfg.data_dir / row["cache_path"]
        assert cache.read_bytes() == CONTENT
        assert not route_manifest(conn, cfg).errors
        with audit(outside):
            for form, raw in FORMS.items():
                value = raw or str(outside / "outside.txt")
                with pytest.raises(PathError):
                    record_entry(
                        conn, cfg.data_dir, source=value, key="call.txt", name="call.txt",
                        content=CONTENT, modified_time=None, origin="sync", format=None,
                        cache_suffix=".txt",
                    )
                with pytest.raises(PathError):
                    cache_name("nested/call.txt", value)
                conn.execute("UPDATE files SET cache_path = ?", (value,))
                assert len(route_manifest(conn, cfg).errors) == 1, form
                assert error_count(sync(cfg)) == 1, form
                file.unlink()
                assert error_count(sync(cfg)) == 1, form
                file.write_bytes(CONTENT)
            conn.execute("UPDATE files SET cache_path = ?", ("../outside/outside.txt",))
            assert len(route_manifest(conn, cfg).errors) == 1
            assert error_count(sync(cfg)) == 1
            conn.execute("UPDATE files SET cache_path = ?", (row["cache_path"],))
            for form, raw in FORMS.items():
                value = raw or str(outside / "outside.txt")
                conn.execute("UPDATE files SET meeting_id = ?", (value,))
                assert len(route_manifest(conn, cfg).errors) == 1, form
                assert error_count(sync(cfg)) == 1, form
            conn.execute("UPDATE files SET meeting_id = ?", (row["meeting_id"],))
            other = cfg.data_dir / "cache/other/call.txt"
            other.parent.mkdir()
            other.write_bytes(CONTENT)
            conn.execute("UPDATE files SET cache_path = 'cache/other/call.txt'")
            assert len(route_manifest(conn, cfg).errors) == 1
            assert error_count(sync(cfg)) == 1
            assert other.read_bytes() == CONTENT
            other.unlink()
            other.parent.rmdir()
            conn.execute("UPDATE files SET cache_path = ?", (row["cache_path"],))
            conn.execute(
                "CREATE TRIGGER reject_update BEFORE UPDATE ON files "
                "BEGIN SELECT RAISE(ABORT, 'test rollback'); END"
            )
            file.write_bytes(CONTENT + b"Speaker: Changed.\n")
            assert error_count(sync(cfg)) == 1
            assert cache.read_bytes() == CONTENT
            conn.execute("DROP TRIGGER reject_update")
            file.write_bytes(CONTENT)
        cache.unlink()
        cache.symlink_to(outside / "outside.txt")
        with audit(outside):
            assert len(route_manifest(conn, cfg).errors) == 1
            assert error_count(sync(cfg)) == 1
            file.write_bytes(CONTENT + b"Speaker: Changed.\n")
            assert error_count(sync(cfg)) == 1
            assert cache.is_symlink()
        cache.unlink()
        cache.parent.rmdir()
        cache.parent.symlink_to(outside, target_is_directory=True)
        with audit(outside):
            assert error_count(sync(cfg)) == 1
            assert len(route_manifest(conn, cfg).errors) == 1
        cache.parent.unlink()
        cache.parent.parent.rmdir()
        cache.parent.parent.symlink_to(outside, target_is_directory=True)
        with audit(outside):
            assert error_count(sync(cfg)) == 1
            assert len(route_manifest(conn, cfg).errors) == 1


def database_case(outside):
    data = Path("data")
    data.mkdir()
    with audit(outside):
        for suffix in ("", "-wal", "-shm", "-journal"):
            link = data / (MANIFEST_FILE + suffix)
            link.symlink_to(outside / "outside.txt")
            with pytest.raises(ManifestError, match="invalid manifest path"):
                open_manifest(data)
            link.unlink()

        # Native database libraries can follow the main link before naming sidecars.
        nested = data / "nested"
        nested.mkdir()
        for name, suffix, operation, error in (
            (MANIFEST_FILE, "-wal", lambda: open_manifest(data), ManifestError),
            ("catalog.sqlite", "-journal", lambda: _enter(open_catalog(data)), PathError),
            ("layers.duckdb", ".wal", lambda: store_file(data), StoreError),
        ):
            target = nested / (name + ".real")
            target.touch()
            (data / name).symlink_to(target.resolve())
            target.with_name(target.name + suffix).symlink_to(outside / "outside.txt")
            with pytest.raises(error):
                operation()


def _enter(manager):
    with manager:
        pytest.fail("unsafe path was used")


def auxiliary_case(outside):
    source = Path("sample.txt")
    source.write_text("Ada: Budget approved.")
    root = Path("local")
    root.mkdir()
    with audit(outside):
        for name, operation, error in (
            ("layers.duckdb", lambda: open_store_reader(root, guarded=False), StoreError),
            ("layers.duckdb", lambda: ingest(source, root, "hash"), StoreError),
            ("audit.jsonl", lambda: audit_change(root, "test", "sample"), PathError),
            ("catalog.sqlite", lambda: _enter(open_catalog(root)), PathError),
            ("replies.jsonl", lambda: _enter(replay(root)), PathError),
        ):
            link = root / name
            link.symlink_to(outside / "outside.txt")
            with pytest.raises(error):
                operation()
            assert link.is_symlink()
            link.unlink()


def drive_case(outside):
    path = Path("mnv.yaml")
    path.write_text(
        "sources:\n  team: {type: gdrive, credentials_env: TEST_DRIVE, folder_ids: [root]}\n"
        "collections:\n  eng: {}\n"
        "routing:\n  rules:\n    - name: 'Ana // Ben'\n      collection: eng\n"
    )
    cfg = load_config(path)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TEST_DRIVE", "unused")
        patch.setattr(gdrive, "open_drive", lambda _: object())
        fetched = []
        listing = gdrive.DriveListing([])

        def fetch(service, item, limits):
            assert limits == cfg.limits
            fetched.append(item.id)
            return CONTENT

        patch.setattr(gdrive, "fetch", fetch)
        patch.setattr(gdrive, "list_tree", lambda *args: listing)
        with audit(outside):
            for form, raw in FORMS.items():
                value = raw or str(outside / "outside.txt")
                item = gdrive.DriveFile(value, "call.txt", "call.txt", "text/plain", None, None)
                listing.files[:] = [item]
                assert error_count(sync(cfg)) == 1, form
            assert not fetched
            titles = [
                "Ana // Ben", "Notes w/", "A: review of plan", r"Plan \ review",
                "Q1%2FQ2 report",
            ]
            def files(prefix, names, mime):
                return [
                    gdrive.DriveFile(f"{prefix}-{i}", title, title, mime, None, None)
                    for i, title in enumerate(names)
                ]

            accepted = files("doc", titles, gdrive.DOC_MIME)
            uploads = [title + ".txt" for title in titles] + ["Line\nbreak.txt"]
            accepted.extend(files("file", uploads, "text/plain"))
            dotted = ["...", "../../outside.txt"]
            skipped = files("skip-doc", dotted, gdrive.DOC_MIME)
            skipped.extend(files("skip-file", titles + ["notes", ".draft"] + dotted, "text/plain"))
            listing.files[:] = accepted + skipped
            writes = []
            manifest = (cfg.data_dir / MANIFEST_FILE).resolve()
            database = {manifest.with_name(manifest.name + suffix) for suffix in ("", "-wal", "-shm", "-journal")}

            def record_writes(event, args):
                if event == "open" and not isinstance(args[0], int) and args[2] & ACCESS_MODE:
                    target = Path(os.fsdecode(args[0])).resolve()
                    if target not in database and not target.is_dir():
                        writes.append(target)

            sys.addaudithook(record_writes)
            result = sync(cfg)
            assert not result.failed
            assert len(result.lines) == 2 * len(accepted) + len(skipped)
            assert sorted(fetched) == sorted(item.id for item in accepted)
            for item in skipped:
                assert f"skipped\tteam\t{item.name}" in result.lines
            for item in accepted:
                label = item.name.replace("\n", " ")
                assert any(line.startswith(f"new\tteam\t{label}\t") for line in result.lines)
            cache = (cfg.data_dir / "cache" / "team").resolve()
            assert len(writes) >= len(accepted)
            assert all(target.parent == cache for target in writes), writes
            with closing(open_manifest(cfg.data_dir)) as conn:
                rows = {row["source_file_id"]: row for row in conn.execute("SELECT * FROM files")}
                assert set(rows) == {item.id for item in accepted}
                for item in accepted:
                    row = rows[item.id]
                    assert row["name"] == item.name
                    target = cfg.data_dir / row["cache_path"]
                    assert target.resolve().parent == cache
                    assert target.name == cache_name(item.id, ".txt")
                    assert target.read_bytes() == CONTENT
                run = route_manifest(conn, cfg)
                assert run.decisions[rows["doc-0"]["meeting_id"]].collection == "eng"
            item = gdrive.DriveFile("valid", "call.txt", "call.txt", "text/plain", None, None)
            listing.files[:] = [item]
            assert not sync(cfg).failed
            item = gdrive.DriveFile("valid", "moved.txt", "moved.txt", "text/plain", None, None)
            listing.files[:] = [item]
            result = sync(cfg)
            assert not result.failed
            assert result.lines[0].endswith("\tcall")


def collection_case(outside):
    cfg = config()
    index = cfg.index_dir
    index.mkdir()
    collection = index / "eng"
    store = collection / "layers.duckdb"
    with audit(outside):
        lock = index / LOCK_FILE
        lock.symlink_to(outside / "outside.txt")
        with pytest.raises(PathError):
            build(cfg)
        lock.unlink()
        for raw in FORMS.values():
            value = raw or str(outside)
            invalid = Path("invalid.yaml")
            invalid.write_text(f"sources:\n  '{value}': {{type: folder, path: input}}\n")
            with pytest.raises(ConfigError):
                load_config(invalid)
            with pytest.raises((ConfigError, ValueError)):
                resolve_stores(cfg, collections=[value])
            with pytest.raises((ConfigError, ValueError)):
                build(cfg, collection=value)
        collection.symlink_to(outside, target_is_directory=True)
        with pytest.raises(PathError):
            build(cfg)
        with pytest.raises(ConfigError, match="invalid collection path"):
            resolve_stores(cfg)
        collection.unlink()
        collection.mkdir()
        for link in (store, collection / "layers.duckdb.wal", collection / "layers.duckdb.tmp"):
            link.symlink_to(outside / "outside.txt")
            with pytest.raises(StoreError, match="invalid store path"):
                build(cfg)
            with pytest.raises(StoreError, match="invalid store path"):
                open_find_store(resolve_stores(cfg)[0])
            link.unlink()
        for name in (".layers-staging", ".layers-staging-old", "layers.duckdb.tmp"):
            link = collection / name
            link.symlink_to(outside, target_is_directory=True)
            with pytest.raises(PathError), staged_store(store, exists=False):
                pytest.fail("unsafe staging path was used")
            link.unlink()


def archive_case(outside):
    document = docx.Document()
    document.add_paragraph("Speaker: Synthetic example.")
    raw = io.BytesIO()
    document.save(raw)
    with zipfile.ZipFile(raw, "a") as archive:
        archive.writestr("../outside/outside.txt", b"bad")
        archive.writestr(str(outside / "outside.txt"), b"bad")
    with audit(outside):
        assert docx_lines(raw.getvalue()) == ["Speaker: Synthetic example."]


def control_case(outside):
    alias = Path("alias")
    alias.symlink_to(outside / "outside.txt")
    with pytest.raises(AssertionError), audit(outside) as events:
        alias.read_bytes()
    assert len(events) == 1 and events[0][2] & ACCESS_MODE == os.O_RDONLY


@pytest.mark.parametrize(
    "case", ["control", "manifest", "database", "auxiliary", "drive", "collection", "archive"]
)
def test_derived_paths(tmp_path, case):
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "outside.txt"
    sentinel.write_bytes(CONTENT)
    work = tmp_path / "work"
    work.mkdir()
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), case, str(outside)],
        cwd=work, capture_output=True, text=True, check=False,
    )
    assert sentinel.read_bytes() == CONTENT
    assert list(outside.iterdir()) == [sentinel]
    assert result.returncode == 0, result.stderr


if __name__ == "__main__":
    globals()[sys.argv[1] + "_case"](Path(sys.argv[2]))


def test_source_path_resolves_the_folder_and_keeps_the_name(tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "real"
    folder.mkdir()
    (folder / "target.txt").write_text("Ada: Hello.\n")
    (folder / "alias.txt").symlink_to("target.txt")
    (tmp_path / "linked").symlink_to(folder, target_is_directory=True)
    monkeypatch.chdir(folder)

    assert source_path(Path("target.txt")) == folder / "target.txt"
    assert source_path(tmp_path / "linked/target.txt") == folder / "target.txt"
    assert source_path(tmp_path / "linked/alias.txt") == folder / "alias.txt"


def test_source_path_takes_the_spelling_of_the_folder_listing(tmp_path, monkeypatch):
    """A fake file system that ignores letter case and Unicode form, on every platform."""
    root = tmp_path.resolve()
    folder = root / "Caf\u00e9"
    entries = {root: ["Caf\u00e9", "other"], folder: ["Alias.txt", "Copy.txt", "Target.txt"]}
    inodes = {"caf\u00e9": 1, "other": 2, "alias.txt": 3, "target.txt": 4, "copy.txt": 4}
    real_listdir, real_lstat = os.listdir, os.lstat

    def lstat(path, **options):
        path = Path(path)
        name = unicodedata.normalize("NFC", path.name).casefold()
        if path.is_relative_to(root) and path != root:
            if name not in inodes:
                raise FileNotFoundError(path)
            return os.stat_result((0o100644, inodes[name], 1, 1, 0, 0, 0, 0, 0, 0))
        return real_lstat(path, **options)

    monkeypatch.setattr(Path, "resolve", lambda self, strict=False: self)
    monkeypatch.setattr(os, "listdir", lambda path: entries.get(Path(path)) or real_listdir(path))
    monkeypatch.setattr(os, "lstat", lstat)

    for typed in ("Caf\u00e9", "CAF\u00c9", "cafe\u0301"):
        assert source_path(root / typed / "target.TXT") == folder / "Target.txt"
        # A hard link shares the inode, and a link has its own.
        assert source_path(root / typed / "copy.txt") == folder / "Copy.txt"
        assert source_path(root / typed / "ALIAS.txt") == folder / "Alias.txt"
    assert source_path(folder / "missing.txt") == folder / "missing.txt"


def test_source_path_ignores_a_vanished_entry_and_looks_a_name_up_once(tmp_path, monkeypatch):
    folder = tmp_path.resolve()
    (folder / "Notes.txt").write_text("Ada: Hello.\n")
    checked = []
    real_lstat = os.lstat

    def lstat(path, **options):
        name = Path(path).name
        checked.append(name)
        if name == "Gone.txt":
            raise FileNotFoundError(path)
        # A second name that only the inode relates to the entry, so every entry is compared.
        return real_lstat(folder / "Notes.txt" if name == "SHORT.TXT" else path, **options)

    monkeypatch.setattr(Path, "resolve", lambda self, strict=False: self)
    monkeypatch.setattr(os, "lstat", lstat)
    listings = {parent: {part: part} for parent, part in zip(reversed(folder.parents), folder.parts[1:])}
    listings[folder] = {"Gone.txt": "Gone.txt", "Notes.txt": "Notes.txt"}

    for _ in range(2):
        assert source_path(folder / "SHORT.TXT", listings) == folder / "Notes.txt"
    assert checked == ["SHORT.TXT", "Gone.txt", "Notes.txt"]


def test_source_path_keeps_a_component_of_an_unlisted_folder(tmp_path, monkeypatch):
    def deny(path):
        raise PermissionError(path)

    monkeypatch.setattr(os, "listdir", deny)
    assert source_path(tmp_path / "Notes/a.txt") == tmp_path.resolve() / "Notes/a.txt"
