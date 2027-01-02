"""Load the language detection model fast (SEM-003).

py3langid ships its model as an LZMA file. Unpacking it takes most of the start of a command that
needs the language of a question. The unpacked copy therefore stays in the user's cache folder. It
holds only public model data. A missing, damaged or unwritable copy costs time, never a result.
"""

import lzma
import os
import shutil
import sys
import time
import zipfile
from array import array
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from py3langid.langid import MODEL_DIR, MODEL_FILE, LanguageIdentifier

from mnv.path_checks import TEMP_PREFIX

SOURCE = MODEL_DIR / MODEL_FILE
_FREE_BYTES = 200_000_000
_LEFTOVER_SECONDS = 3600
# A damaged, missing or forbidden file. RuntimeError: the user has no home folder.
_UNUSABLE = (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile, lzma.LZMAError, RuntimeError)


def cache_folder() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "mnv"
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "mnv" / "Cache"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "mnv"


def load_detector() -> LanguageIdentifier:
    try:
        # The name follows the packed model, so another py3langid never reads this copy.
        digest = sha256(SOURCE.read_bytes()).hexdigest()[:16]
        copy = cache_folder() / f"langid-{digest}.npz"
        try:
            return _read(copy)
        except _UNUSABLE:
            _unpack(copy)
            return _read(copy)
    except _UNUSABLE:
        return LanguageIdentifier.from_model_file(SOURCE, norm_probs=True)


def _unpack(copy: Path) -> None:
    copy.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if shutil.disk_usage(copy.parent).free < _FREE_BYTES:
        raise OSError("not enough free space for the copy")
    with NamedTemporaryFile(dir=copy.parent, prefix=TEMP_PREFIX, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with lzma.open(SOURCE) as packed:
                shutil.copyfileobj(packed, stream, length=1 << 20)
        except BaseException:
            stream.close()
            temporary.unlink()
            raise
    try:
        os.replace(temporary, copy)
    finally:
        temporary.unlink(missing_ok=True)
    # A stopped command leaves its file. A young one may belong to a command that still writes.
    for leftover in copy.parent.glob(TEMP_PREFIX + "*"):
        if time.time() - leftover.stat().st_mtime > _LEFTOVER_SECONDS:
            leftover.unlink()


def _read(copy: Path) -> LanguageIdentifier:
    """Build the detector as py3langid does."""
    with np.load(copy, allow_pickle=False) as data:
        # NumPy stops where the header of an array says, so a damaged header would skip the CRC-32.
        if data.zip.testzip() is not None:
            raise ValueError("damaged copy")
        return LanguageIdentifier(
            data["ptc"], data["pc"], data["classes"].tolist(), _integers(data["nextmove"]),
            data["out_feat"].tolist(), norm_probs=True, tk_row=_integers(data["nextmove_row"]),
        )


def _integers(values: np.ndarray) -> array:
    """The detector walks these values in Python, where an array is faster than NumPy."""
    integers = array({2: "H", 4: "I"}[values.dtype.itemsize])
    integers.frombytes(memoryview(values).cast("B"))
    return integers
