"""SQLite principals, grants and effective access (ACC-001, ACC-002, ACC-006)."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class CatalogError(Exception):
    """A catalog operation could not be applied."""


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    name TEXT PRIMARY KEY NOT NULL CHECK(length(trim(name)) > 0),
    is_admin INTEGER NOT NULL DEFAULT 0 CHECK(is_admin IN (0,1)),
    disabled INTEGER NOT NULL DEFAULT 0 CHECK(disabled IN (0,1))
);
"""


@contextmanager
def open_catalog(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(data_dir / "catalog.sqlite", isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(_SCHEMA)
        yield db


def change_user(db, name, operation):
    """Apply a role or lifecycle operation within the caller's write transaction."""
    row = db.execute("SELECT is_admin, disabled FROM users WHERE name=?", (name,)).fetchone()
    if row is None:
        raise CatalogError("user does not exist")
    if row["is_admin"] and not row["disabled"] and operation in ("remove", "no-admin", "disable"):
        count = db.execute("SELECT count(*) FROM users WHERE is_admin=1 AND disabled=0").fetchone()
        if count[0] == 1:
            raise CatalogError("cannot remove, demote or disable the last enabled admin")
    if operation == "remove":
        db.execute("DELETE FROM users WHERE name=?", (name,))
    elif operation in ("admin", "no-admin"):
        db.execute("UPDATE users SET is_admin=? WHERE name=?", (operation == "admin", name))
    else:
        db.execute("UPDATE users SET disabled=? WHERE name=?", (operation == "disable", name))
