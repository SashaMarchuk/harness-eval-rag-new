"""Input validation for the local translation benchmark."""

from urllib.request import urlopen

LANGUAGES = ("es", "fr", "de", "uk")


def validate_rows(rows):
    if set(rows) != {*LANGUAGES, "en"}:
        raise ValueError("incomplete language set")
    count = len(rows["en"])
    for lines in rows.values():
        if not count or len(lines) != count or any(not line.strip() for line in lines):
            raise ValueError("empty or misaligned input")
