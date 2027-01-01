"""The unpacked copy of the language model gives the same languages as the packed one."""

import lzma
from pathlib import Path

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


@pytest.mark.parametrize("damage", ["one byte", "cut", "empty", "text", "other arrays"])
def test_damaged_copy_is_replaced(folder, original, damage):
    load_detector()
    (copy,) = folder.iterdir()
    good = copy.read_bytes()
    if damage == "other arrays":
        np.savez(copy, ptc=np.zeros(3))
    else:
        middle = len(good) // 4
        copy.write_bytes({
            "one byte": good[:middle] + bytes([good[middle] ^ 1]) + good[middle + 1:],
            "cut": good[:middle], "empty": b"", "text": b"no model",
        }[damage])
    assert load_detector().rank(TEXTS[4]) == original.rank(TEXTS[4])
    assert copy.read_bytes() == good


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
