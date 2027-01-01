"""The one system lock of the tool, for Unix and Windows."""

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt


def try_lock(fd: int, *, shared: bool = False) -> bool:
    """Take the lock of an open file without waiting, exclusive unless `shared`. Closing the file releases it."""
    # Windows reports a held lock as PermissionError. On Unix that is a real fault.
    held = BlockingIOError if fcntl else PermissionError
    try:
        if fcntl:
            fcntl.flock(fd, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        else:
            # Windows locks a byte range. The range may lie past the end of an empty file.
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except held:
        return False
    return True
