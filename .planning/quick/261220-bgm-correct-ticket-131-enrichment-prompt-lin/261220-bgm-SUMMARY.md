---
status: complete
---
# Ticket 131

Commit `ae9c3c0` reads window membership and projects its text spans onto the original utterance positions. Complete utterances still supply meeting-wide item validation and language detection.

The offline CLI regression reproduced the ownership-based prompt mismatch. The corrected prompts matched all expected segment data blocks. All 86 enrichment tests passed. The full suite passed all 2,223 selected tests, with five real-model tests deselected by project configuration. Ruff passed.
