"""The unpacked copy of the language model gives the same languages as the packed one."""

import lzma
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from py3langid.langid import LanguageIdentifier

from mnv import language_detector
from mnv.language_detector import SOURCE, load_detector

TEXTS = (
    "", "   ", "12345 !?", "a", "Customers on annual plans were charged twice in October.",
    "Рахунок клієнта подвоївся через помилку.", "La reunión será el lunes por la mañana",
    "Die Besprechung beginnt am Montag.", "会議は月曜日の朝に始まります", "srpski jezik i hrvatski jezik",
    "RELEASE NOTES", "\ud800", "mixed: реліз release вийшов today",
)


@pytest.fixture
def folder(tmp_path, monkeypatch):
    path = tmp_path / "cache" / "mnv"
    monkeypatch.setattr(language_detector, "cache_folder", lambda: path)
    return path


@pytest.fixture(scope="module")
def original():
    return LanguageIdentifier.from_model_file(SOURCE, norm_probs=True)


def assert_same(detector, original):
    for name in LanguageIdentifier.__slots__:
        mine, theirs = getattr(detector, name), getattr(original, name)
        if name == "_full_model":
            continue  # The same three arrays again.
        if isinstance(theirs, np.ndarray):
            assert mine.dtype == theirs.dtype and np.array_equal(mine, theirs), name
        else:
            assert type(mine) is type(theirs) and mine == theirs, name
    for text in TEXTS:
        assert detector.rank(text) == original.rank(text)
        assert detector.classify(text) == original.classify(text)


def test_second_load_reads_only_the_copy(folder, original, monkeypatch):
    assert_same(load_detector(), original)
    (copy,) = folder.iterdir()
    written = copy.stat().st_mtime_ns
    monkeypatch.setattr(lzma, "open", lambda *args, **options: pytest.fail("unpacked again"))
    assert_same(load_detector(), original)
    assert [path.name for path in folder.iterdir()] == [copy.name]
    assert copy.stat().st_mtime_ns == written


@pytest.mark.parametrize("damage", ["one byte", "first header", "header value", "last header", "cut", "empty", "text", "other arrays"])
def test_damaged_copy_is_replaced(folder, original, damage):
    load_detector()
    (copy,) = folder.iterdir()
    good = copy.read_bytes()
    if damage == "other arrays":
        np.savez(copy, ptc=np.zeros(3))
    else:
        middle = len(good) // 4

        def changed(offset, value):
            assert good[offset] != value
            return good[:offset] + bytes([value]) + good[offset + 1:]

        header = good.index(b"{'descr'")
        last = good.rindex(b"{'descr'")
        copy.write_bytes({
            "one byte": changed(middle, good[middle] ^ 1),
            # NumPy reads these texts before the data and would stop early or fail in its own way.
            "first header": changed(header + 1, ord("&")),
            "header value": changed(good.index(b"f2", header), ord("i")),
            "last header": changed(good.index(b"(", last) + 1, ord("0")),
            "cut": good[:middle], "empty": b"", "text": b"no model",
        }[damage])
    assert load_detector().rank(TEXTS[4]) == original.rank(TEXTS[4])
    assert copy.read_bytes() == good


def test_copy_is_named_after_the_packed_model(folder, tmp_path, monkeypatch):
    load_detector()
    other = tmp_path / "other.npz.xz"
    other.write_bytes(lzma.compress(lzma.decompress(SOURCE.read_bytes()), preset=0))
    monkeypatch.setattr(language_detector, "SOURCE", other)
    load_detector()
    assert len(list(folder.iterdir())) == 2


def test_copy_appears_only_when_it_is_complete(folder, monkeypatch):
    replace = language_detector.os.replace

    def checked(source, target):
        assert not target.exists()
        assert source.read_bytes() == lzma.decompress(SOURCE.read_bytes())
        replace(source, target)

    monkeypatch.setattr(language_detector.os, "replace", checked)
    load_detector()
    assert len(list(folder.iterdir())) == 1


def test_old_leftovers_are_removed(folder):
    folder.mkdir(parents=True)
    old, young = folder / ".mnv-tmp-old", folder / ".mnv-tmp-young"
    for path in (old, young):
        path.write_bytes(b"part")
    os.utime(old, (0, 0))
    load_detector()
    assert young.exists() and not old.exists()


def test_full_disk_writes_nothing(folder, original, monkeypatch):
    monkeypatch.setattr(language_detector.shutil, "disk_usage", lambda path: SimpleNamespace(free=10))
    assert_same(load_detector(), original)
    assert list(folder.iterdir()) == []


def test_folder_that_cannot_be_used(folder, original):
    folder.parent.mkdir()
    folder.write_text("a file")
    assert_same(load_detector(), original)
    assert folder.read_text() == "a file"


def test_failed_unpacking_leaves_no_file(folder, original, monkeypatch):
    def full(*args, **options):
        raise OSError("No space left on device")

    monkeypatch.setattr(language_detector.shutil, "copyfileobj", full)
    monkeypatch.setattr(LanguageIdentifier, "from_model_file", lambda *args, **options: original)
    assert load_detector() is original
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize(("platform", "variables", "expected"), [
    ("darwin", {}, "home/Library/Caches/mnv"),
    ("linux", {}, "home/.cache/mnv"),
    ("linux", {"XDG_CACHE_HOME": "xdg"}, "xdg/mnv"),
    ("win32", {"LOCALAPPDATA": "local"}, "local/mnv/Cache"),
])
def test_cache_folder(tmp_path, monkeypatch, platform, variables, expected):
    monkeypatch.setattr(language_detector.sys, "platform", platform)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    for name in ("XDG_CACHE_HOME", "LOCALAPPDATA"):
        monkeypatch.delenv(name, raising=False)
    for name, value in variables.items():
        monkeypatch.setenv(name, str(tmp_path / value))
    assert language_detector.cache_folder() == tmp_path / expected
