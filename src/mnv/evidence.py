"""Collect English-mode source evidence without changing ranked text or summaries."""

from collections import defaultdict
from dataclasses import replace

# Use membership instead of start/end times. A long utterance may span several
# windows and belong to a segment other than the one containing its last piece.
_MEMBERS = {
    "utterance": "SELECT utterance_id AS id, * FROM utterances",
    "meeting": "SELECT meeting_id AS id, * FROM utterances",
    "window": "SELECT unnest(window_ids) AS id, * FROM utterances",
    "segment": """
        SELECT s.segment_id AS id, u.*
        FROM segments s JOIN utterances u USING (meeting_id)
        WHERE u.segment_id = s.segment_id OR list_has_any(s.window_ids, u.window_ids)
    """,
    "item": """
        SELECT i.item_id AS id, u.*
        FROM items i JOIN utterances u USING (meeting_id)
        WHERE u.position BETWEEN i.first_utterance AND i.last_utterance
    """,
}


def evidence(conn, kinds):
    """Fetch source rows in batches, returning one projection per requested id."""
    groups = defaultdict(list)
    for item_id, kind in kinds.items():
        groups[kind if kind in _MEMBERS else "item"].append(item_id)
    result = {}
    for kind, ids in groups.items():
        rows = conn.execute(
            f"""SELECT id, string_agg(text_original, chr(10) ORDER BY position),
                       string_agg(text, chr(10) ORDER BY position),
                       CASE WHEN count(DISTINCT language) = 1 THEN min(language) ELSE 'mixed' END
                FROM ({_MEMBERS[kind]}) WHERE id IN (SELECT unnest(?)) GROUP BY id""",
            [ids],
        ).fetchall()
        for item_id, original, source, language in rows:
            result[item_id] = {"text_original": original, "language": language}
            if kind != "utterance":
                result[item_id]["source_text"] = source
    return result


def project(conn, candidates):
    fields = evidence(conn, {key: item.item_type for key, item in candidates.items()})
    return {key: replace(item, **fields[key]) for key, item in candidates.items()}
