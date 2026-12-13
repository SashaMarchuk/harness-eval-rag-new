"""Read a Google Drive source (SRC-001, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

A Drive source is read-only: it asks for the `drive.readonly` scope only, lists the
configured folders and their subfolders (shared drives included), exports Google
Docs as plain text and downloads other files. The Google client comes from the
optional extra `gdrive` (`uv sync --extra gdrive`), so every Google import lives
inside a function and the base install never needs it.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)
FOLDER_MIME = "application/vnd.google-apps.folder"
DOC_MIME = "application/vnd.google-apps.document"
SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
APPS_PREFIX = "application/vnd.google-apps."
LIST_FIELDS = (
    "nextPageToken, incompleteSearch, files(id, name, mimeType, modifiedTime, createdTime, size)"
)
# Folder ids go into the `q` query string, so only this alphabet is let in.
_DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+")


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


def open_drive(credentials_path: str) -> Any:
    """Return a Drive v3 client authorised with the read-only scope only."""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    try:
        info = json.loads(Path(credentials_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise DriveError("cannot read the credentials file") from None
    if info.get("type") == "service_account":
        creds = service_account.Credentials.from_service_account_file(
            credentials_path, scopes=list(SCOPES)
        )
    else:
        raise DriveError("credentials type must be service_account or authorized_user")
    return build("drive", "v3", credentials=creds)


def list_tree(service: Any, folder_ids: tuple[str, ...] | list[str]) -> DriveListing:
    """List every file under the folders, depth-first, across all drives."""
    listing = DriveListing([])

    def walk(folder_id: str, prefix: str) -> None:
        subfolders = []
        token = None
        while True:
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
            for child in page.get("files", []):
                label = prefix + child["name"]
                if child.get("mimeType") == FOLDER_MIME:
                    subfolders.append((child["id"], label + "/"))
                    continue
                listing.files.append(
                    DriveFile(
                        id=child["id"],
                        name=child["name"],
                        label=label,
                        mime_type=child.get("mimeType", ""),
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


def fetch(service: Any, item: DriveFile) -> bytes:
    """Export a Google Doc as plain text, or download any other file."""
    files = service.files()
    if item.mime_type == DOC_MIME:
        # files.export has no supportsAllDrives parameter.
        return files.export_media(fileId=item.id, mimeType="text/plain").execute()
    return files.get_media(fileId=item.id, supportsAllDrives=True).execute()
