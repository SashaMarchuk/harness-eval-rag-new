---
phase: 12-meeting-api-get-api-meetings-id-ticket-21-api-002
reviewed: 2026-12-06T03:28:40Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - pyproject.toml
  - src/mnv/api.py
  - src/mnv/index.py
  - tests/test_api_meeting.py
  - tests/test_console_script.py
  - tests/test_index.py
  - uv.lock
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 12 Code Review

## Narrative Findings (AI reviewer)

### WR-01: Invalid index data bypasses the 503 response

**File:** `src/mnv/api.py:27`

An empty JSON object in place of the meeting list produces a 404. An empty object in place of the matched meeting's utterance list produces a 200 with an empty list. Non-string titles and string timestamps can also reach a 200 response. These values are valid JSON, so the exception handler alone does not catch them.

Validate the collection and field types the endpoint reads. Keep the existing 503 body and use the stored integer timestamp directly when formatting time.
