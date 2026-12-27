"""Catalog operations for host-managed API keys."""

import hashlib
import secrets
from dataclasses import dataclass
from pathlib import Path

from mnv.catalog import CatalogError, open_catalog, readable_collections
from mnv.diagnostics import Diagnostic


@dataclass(frozen=True)
class Identity:
    user: str
    hint: str
    key_id: int


def authenticate(data_dir: Path, key: str, collections) -> tuple[Identity, set[str] | None] | None:
    """Validate the key and snapshot current grants in the same short transaction."""
    digest = hashlib.sha256(key.encode("ascii")).hexdigest()
    with open_catalog(data_dir) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """
            UPDATE api_keys SET last_used_at = CURRENT_TIMESTAMP
            WHERE digest = ? AND revoked_at IS NULL
              AND (expires IS NULL OR date(expires) > date('now'))
              AND user IN (SELECT name FROM users WHERE disabled = 0)
            RETURNING user, hint, id
            """,
            (digest,),
        ).fetchone()
        if row is None:
            # Preserve known key metadata for the denial audit without granting access.
            denied = db.execute(
                "SELECT user, hint, id FROM api_keys WHERE digest = ?", (digest,)
            ).fetchone()
            return (Identity(*denied), None) if denied else None
        identity = Identity(*row)
        readable = readable_collections(db, identity.user, collections)
        db.commit()
        return identity, readable


def create_key(db, user, expires):
    key = "mnv_" + secrets.token_urlsafe(32)
    digest = hashlib.sha256(key.encode("ascii")).hexdigest()
    row = db.execute(
        "INSERT INTO api_keys(digest,hint,user,expires) VALUES (?,?,?,?)",
        (digest, "mnv_…" + key[-4:], user, expires),
    )
    return key, str(row.lastrowid)


def revoke_key(db, key_id: str):
    if not key_id.isascii() or not key_id.isdecimal():
        raise CatalogError(Diagnostic("key ID must be a decimal integer"))
    result = db.execute(
        "UPDATE api_keys SET revoked_at=CURRENT_TIMESTAMP WHERE id=? AND revoked_at IS NULL",
        (key_id,),
    )
    if not result.rowcount:
        raise CatalogError(Diagnostic("no active key with that ID"))
