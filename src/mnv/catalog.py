"""SQLite principals, grants and effective access (ACC-001, ACC-002, ACC-006)."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from mnv.diagnostics import Diagnostic
from mnv.path_checks import child


class CatalogError(Exception):
    """A catalog operation could not be applied."""


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    name TEXT PRIMARY KEY NOT NULL CHECK(length(trim(name)) > 0),
    is_admin INTEGER NOT NULL DEFAULT 0 CHECK(is_admin IN (0,1)),
    disabled INTEGER NOT NULL DEFAULT 0 CHECK(disabled IN (0,1))
);

CREATE TABLE IF NOT EXISTS teams (
    name TEXT PRIMARY KEY NOT NULL CHECK(length(trim(name)) > 0)
);
CREATE TABLE IF NOT EXISTS memberships (
    team TEXT NOT NULL REFERENCES teams(name) ON DELETE CASCADE,
    user TEXT NOT NULL REFERENCES users(name) ON DELETE CASCADE,
    PRIMARY KEY (team, user)
);
CREATE TABLE IF NOT EXISTS grants (
    collection TEXT NOT NULL CHECK(length(trim(collection)) > 0),
    user TEXT REFERENCES users(name) ON DELETE CASCADE,
    team TEXT REFERENCES teams(name) ON DELETE CASCADE,
    CHECK(user IS NULL OR team IS NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS grants_user ON grants(collection, user) WHERE user IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS grants_team ON grants(collection, team) WHERE team IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS grants_anyone ON grants(collection)
    WHERE team IS NULL AND user IS NULL;
CREATE TABLE IF NOT EXISTS api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    digest TEXT NOT NULL UNIQUE,
    hint TEXT NOT NULL,
    user TEXT NOT NULL REFERENCES users(name) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires TEXT,
    last_used_at TEXT,
    revoked_at TEXT
);
"""


@contextmanager
def open_catalog(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("-wal", "-shm", "-journal"):
        child(data_dir, "catalog.sqlite" + suffix)
    with closing(sqlite3.connect(child(data_dir, "catalog.sqlite"), isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(_SCHEMA)
        yield db


def change_user(db, name, operation):
    """Apply a role or lifecycle operation within the caller's write transaction."""
    row = db.execute("SELECT is_admin, disabled FROM users WHERE name=?", (name,)).fetchone()
    if row is None:
        raise CatalogError(Diagnostic("user does not exist"))
    if row["is_admin"] and not row["disabled"] and operation in ("remove", "no-admin", "disable"):
        count = db.execute("SELECT count(*) FROM users WHERE is_admin=1 AND disabled=0").fetchone()
        if count[0] == 1:
            raise CatalogError(Diagnostic("cannot remove, demote or disable the last enabled admin"))
    if operation == "remove":
        db.execute("DELETE FROM users WHERE name=?", (name,))
    elif operation in ("admin", "no-admin"):
        db.execute("UPDATE users SET is_admin=? WHERE name=?", (operation == "admin", name))
    else:
        db.execute("UPDATE users SET disabled=? WHERE name=?", (operation == "disable", name))


def readable_collections(db: sqlite3.Connection, user: str, collections) -> set[str]:
    """Resolve access in one SQLite snapshot against the configured collection names."""
    available = set(collections)
    rows = db.execute(
        """
        SELECT u.is_admin, g.collection
        FROM users AS u
        LEFT JOIN grants AS g ON u.is_admin = 0 AND (
            (g.user IS NULL AND g.team IS NULL)
            OR g.user = u.name
            OR g.team IN (SELECT team FROM memberships WHERE user = u.name)
        )
        WHERE u.name = ? AND u.disabled = 0
        """,
        (user,),
    )
    readable = set()
    for is_admin, collection in rows:
        if is_admin:
            return available
        if collection in available:
            readable.add(collection)
    return readable
