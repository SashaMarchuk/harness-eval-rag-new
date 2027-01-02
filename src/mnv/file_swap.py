"""Replace a store in one atomic step while other programs read it (COL-006)."""

import ctypes
import errno
import os
import sys
import time
from pathlib import Path

WAIT_SECONDS = 2.0


def publish(source: Path, target: Path) -> None:
    """Move `source` over `target`. An open reader keeps the old file, a new one gets the new file."""
    if sys.platform != "win32":
        os.replace(source, target)
        return
    # A program that does not share the file for deletion blocks both ways, often only for a moment.
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            _posix_rename(source, target)
            return
        except OSError:
            pass
        try:
            os.replace(source, target)  # For a file system without the rename above.
            return
        except PermissionError as exc:
            if time.monotonic() >= deadline:
                raise PermissionError(
                    errno.EACCES,
                    "Windows refused to replace it. Close the programs that have it open and repeat the command",
                ) from exc
        time.sleep(0.05)


def _posix_rename(source: Path, target: Path) -> None:
    """Rename as Unix does. `os.replace` on Windows refuses a target that any program has open."""
    from ctypes import wintypes

    name = str(target.absolute())

    class RenameInfo(ctypes.Structure):  # FILE_RENAME_INFO
        _fields_ = (
            ("flags", wintypes.DWORD),
            ("root", wintypes.HANDLE),
            ("length", wintypes.DWORD),
            ("name", wintypes.WCHAR * (len(name.encode("utf-16-le")) // 2 + 1)),
        )

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = (
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
        wintypes.HANDLE,
    )
    kernel.SetFileInformationByHandle.argtypes = (
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
    )
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    # DELETE | SYNCHRONIZE, shared with everyone, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL
    handle = kernel.CreateFileW(str(source.absolute()), 0x00110000, 7, None, 3, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # FILE_RENAME_FLAG_REPLACE_IF_EXISTS | FILE_RENAME_FLAG_POSIX_SEMANTICS
        info = RenameInfo(3, None, len(name.encode("utf-16-le")), name)
        # 22 is FileRenameInfoEx.
        if not kernel.SetFileInformationByHandle(handle, 22, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)
