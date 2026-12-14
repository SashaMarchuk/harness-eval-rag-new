# API Coverage — Google Drive API v3 and google-auth (phase 36, ticket #77)

> Full coverage by default. Opt-outs are explicit, reasoned decisions.

Surface source: the Drive v3 discovery document (revision 20261208), checked on 2026-12-13, plus the google-auth credential loaders. SRC-001 limits a Drive source to reading. It must include subfolders and shared drives and export Google Docs as plain text. Every write method is therefore opted out by the requirement itself.

| capability | decision | reason |
|---|---|---|
| files.list | INTEGRATE | |
| files.get (media download, get_media) | INTEGRATE | |
| files.export (export_media, text/plain) | INTEGRATE | |
| service_account credentials (from_service_account_file) | INTEGRATE | |
| authorized_user credentials (from_authorized_user_file) | INTEGRATE | |
| files.get (metadata) | OPT-OUT | files.list already returns id, name, mimeType, modifiedTime, createdTime and size |
| files.download | OPT-OUT | get_media and export_media already return the bytes; transcripts are small and exports are capped at 10 MB |
| files.create | OPT-OUT | SRC-001: a Drive source is read-only; the drive.readonly scope forbids writes |
| files.update | OPT-OUT | SRC-001: a Drive source is read-only |
| files.copy | OPT-OUT | SRC-001: a Drive source is read-only |
| files.delete | OPT-OUT | SRC-001: a Drive source is read-only |
| files.emptyTrash | OPT-OUT | SRC-001: a Drive source is read-only |
| files.generateIds | OPT-OUT | Helper for creating files; a Drive source is read-only |
| files.generateCseToken | OPT-OUT | Client-side encryption for uploads; a Drive source is read-only |
| files.listLabels | OPT-OUT | Labels are not transcript content; not needed by SRC-001 to SRC-004 |
| files.modifyLabels | OPT-OUT | SRC-001: a Drive source is read-only |
| files.watch | OPT-OUT | Proposal non-goal: no automatic sync; mnv sync is run by a person or a scheduler |
| changes.getStartPageToken | OPT-OUT | Incremental sync is not asked for; sync lists and hashes every file (SRC-003) |
| changes.list | OPT-OUT | Incremental sync is not asked for; sync lists and hashes every file (SRC-003) |
| changes.watch | OPT-OUT | Proposal non-goal: no automatic sync |
| channels.stop | OPT-OUT | No push channels are opened (no watch calls) |
| drives.list | OPT-OUT | Roots are configured folder_ids; shared-drive items come through includeItemsFromAllDrives |
| drives.get | OPT-OUT | Shared-drive metadata is not needed to read files |
| drives.create | OPT-OUT | SRC-001: a Drive source is read-only |
| drives.update | OPT-OUT | SRC-001: a Drive source is read-only |
| drives.delete | OPT-OUT | SRC-001: a Drive source is read-only |
| drives.hide | OPT-OUT | SRC-001: a Drive source is read-only |
| drives.unhide | OPT-OUT | SRC-001: a Drive source is read-only |
| teamdrives.* (create, delete, get, list, update) | OPT-OUT | Deprecated in favour of drives and the all-drives list flags |
| permissions.* (create, delete, get, list, update) | OPT-OUT | Sharing is managed by the folder owner; a Drive source only reads |
| comments.* (create, delete, get, list, update) | OPT-OUT | Comments are not transcript content |
| replies.* (create, delete, get, list, update) | OPT-OUT | Replies are not transcript content |
| revisions.* (delete, get, list, update) | OPT-OUT | Only the current content is synced; the manifest keeps one row per file |
| about.get | OPT-OUT | Account and quota data are not needed |
| apps.get, apps.list | OPT-OUT | Installed Drive apps are not needed |
| accessproposals.* (get, list, resolve) | OPT-OUT | Access requests are an owner task; a Drive source only reads |
| approvals.* (approve, cancel, comment, decline, get, list, reassign, start) | OPT-OUT | Approval workflows are not transcript content and need write access |
| operations.get | OPT-OUT | Only used by long-running files.download, which is opted out |
| OAuth installed-app flow, application default credentials, impersonation | OPT-OUT | SRC-001 names a service-account or authorized-user JSON file only |
