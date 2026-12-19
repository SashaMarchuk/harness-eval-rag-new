"""Catalog operations for host-managed API keys."""

import hashlib
import secrets

from mnv.catalog import CatalogError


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
        raise CatalogError("key ID must be a decimal integer")
    result = db.execute(
        "UPDATE api_keys SET revoked_at=CURRENT_TIMESTAMP WHERE id=? AND revoked_at IS NULL",
        (key_id,),
    )
    if not result.rowcount:
        raise CatalogError("no active key with that ID")
