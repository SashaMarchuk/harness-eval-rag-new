"""Read a Google Drive source (SRC-001, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

A Drive source is read-only: it asks for the `drive.readonly` scope only, lists the
configured folders and their subfolders (shared drives included), exports Google
Docs as plain text and downloads other files. The Google client comes from the
optional extra `gdrive`, so every Google import lives inside a function and the base
install never needs it.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mnv.diagnostics import Diagnostic
from mnv.extras import install_command
from mnv.ingest import ReaderRefusal
from mnv.limits import DEFAULT_LIMITS, Limits
from mnv.search import strip_control_chars

SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)
FOLDER_MIME = "application/vnd.google-apps.folder"
DOC_MIME = "application/vnd.google-apps.document"
SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
APPS_PREFIX = "application/vnd.google-apps."
LIST_FIELDS = (
    "nextPageToken, incompleteSearch, files(id, name, mimeType, modifiedTime, createdTime, size)"
)
# Folder ids go into the `q` query string, so only this alphabet is let in.
# config.py checks configured folder ids with the same pattern.
DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+")


class DriveError(Exception):
    """A Drive call failed; the message never holds the key-file path or its content."""


@dataclass(frozen=True)
class DriveFile:
    id: str
    name: str
    label: str
    mime_type: str
    modified_time: str | None
    created_time: str | None


@dataclass
class DriveListing:
    files: list[DriveFile]
    complete: bool = True
    problems: list[str] = field(default_factory=list)


def _reason(exc: BaseException) -> str:
    """One line for an output field or a diagnostic."""
    reason = " ".join(str(exc).split()) or type(exc).__name__
    return strip_control_chars(reason)


def _call_errors() -> tuple[type[BaseException], ...]:
    """The errors a Drive request raises; imported late, like every Google module.

    The client sends requests through httplib2, whose transport errors (a DNS
    failure, for example) derive from neither `OSError` nor the client's errors.
    """
    import httplib2
    from google.auth.exceptions import GoogleAuthError
    from googleapiclient.errors import Error as ApiClientError
    from requests.exceptions import RequestException

    return ApiClientError, GoogleAuthError, httplib2.HttpLib2Error, RequestException, OSError


def open_drive(credentials_path: str) -> Any:
    """Return a Drive v3 client authorised with the read-only scope only."""
    try:
        from google.auth.exceptions import GoogleAuthError
        from google.oauth2 import credentials as user_credentials
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        errors = _call_errors()
    except ImportError:
        raise DriveError(Diagnostic("needs the gdrive extra ({})", install_command("gdrive"))) from None

    # Fixed texts only: a loader or parser message can quote the path or the key.
    try:
        info = json.loads(Path(credentials_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise DriveError(Diagnostic("cannot read the credentials file")) from None
    kind = info.get("type") if isinstance(info, dict) else None
    try:
        if kind == "service_account":
            creds = service_account.Credentials.from_service_account_file(
                credentials_path, scopes=list(SCOPES)
            )
        elif kind == "authorized_user":
            creds = user_credentials.Credentials.from_authorized_user_file(
                credentials_path, scopes=list(SCOPES)
            )
        else:
            raise DriveError(Diagnostic("credentials type must be service_account or authorized_user"))
    except (GoogleAuthError, ValueError, OSError):
        raise DriveError(Diagnostic("cannot load the credentials")) from None
    try:
        return build("drive", "v3", credentials=creds)
    except errors:
        raise DriveError(Diagnostic("cannot open the Drive client")) from None


def list_tree(service: Any, folder_ids: tuple[str, ...] | list[str]) -> DriveListing:
    """List every file under the folders, depth-first, across all drives.

    A file reachable twice is listed once (the first label wins). A failed page or
    `incompleteSearch` marks the listing incomplete, so the caller removes nothing.
    """
    errors = _call_errors()
    listing = DriveListing([])
    visited: set[str] = set()
    seen: set[str] = set()

    def walk(folder_id: str, prefix: str) -> None:
        if folder_id in visited:
            return
        visited.add(folder_id)
        if not DRIVE_ID.fullmatch(folder_id):
            listing.complete = False
            listing.problems.append(Diagnostic("folder {} has an invalid id", prefix or Diagnostic("root")))
            return
        subfolders = []
        token = None
        while True:
            try:
                page = (
                    service.files()
                    .list(
                        q=f"'{folder_id}' in parents and trashed = false",
                        fields=LIST_FIELDS,
                        pageSize=1000,
                        pageToken=token,
                        supportsAllDrives=True,
                        includeItemsFromAllDrives=True,
                    )
                    .execute()
                )
            except errors as exc:
                listing.complete = False
                listing.problems.append(Diagnostic("cannot list folder {}: {}", folder_id, _reason(exc)))
                break
            if page.get("incompleteSearch"):
                listing.complete = False
                listing.problems.append(Diagnostic("incomplete listing of folder {}", folder_id))
            for child in page.get("files", []):
                name = child["name"]
                mime_type = child.get("mimeType", "")
                if mime_type == FOLDER_MIME and not name.startswith("."):
                    subfolders.append((child["id"], prefix + name + "/"))
                    continue
                if child["id"] in seen:
                    continue
                seen.add(child["id"])
                # A dot folder is reported (and skipped) like a file, never entered.
                label = prefix + name + ("/" if mime_type == FOLDER_MIME else "")
                listing.files.append(
                    DriveFile(
                        id=child["id"],
                        name=name,
                        label=label,
                        mime_type=mime_type,
                        modified_time=child.get("modifiedTime"),
                        created_time=child.get("createdTime"),
                    )
                )
            token = page.get("nextPageToken")
            if not token:
                break
        for child_id, child_prefix in subfolders:
            walk(child_id, child_prefix)

    for folder_id in folder_ids:
        walk(folder_id, "")
    return listing


def fetch(service: Any, item: DriveFile, limits: Limits = DEFAULT_LIMITS) -> bytes:
    """Export a Google Doc as plain text, or download any other file."""
    errors = _call_errors()
    files = service.files()
    try:
        if item.mime_type == DOC_MIME:
            # files.export has no supportsAllDrives parameter.
            request = files.export_media(fileId=item.id, mimeType="text/plain")
        else:
            request = files.get_media(fileId=item.id, supportsAllDrives=True)
        return _stream(request, limits)
    except errors as exc:
        raise DriveError(Diagnostic("{}", _reason(exc))) from None


def _stream(request: Any, limits: Limits) -> bytes:
    from google.auth.transport.requests import AuthorizedSession

    # The discovery client's execute() buffers the whole response, even for exports.
    budget = limits.max_file_mb << 20
    content = bytearray()
    with AuthorizedSession(request.http.credentials) as session, session.get(
        request.uri, headers=request.headers, stream=True, timeout=limits.timeout_s
    ) as response:
        response.raise_for_status()
        for chunk in response.iter_content(chunk_size=65536):
            if len(content) + len(chunk) > budget:
                raise ReaderRefusal("max_file_mb")
            content.extend(chunk)
    return bytes(content)
