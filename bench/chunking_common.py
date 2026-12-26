from unittest.mock import patch

from candidates.embeddings.current import Adapter as Reference

from mnv.windows import Record, Window, _split_turn, token_count, unit_text


class Alternative(Reference):
    def build(self, meetings, index):
        with patch("mnv.layers.build_windows", self.build_windows):
            super().build(meetings, index)

    def build_windows(self, records, *, max_tokens, overlap_max_tokens):
        # All alternatives use disjoint spans. Keep offsets in the original text.
        if not records:
            return []
        text = "\n".join(record.text for record in records)
        spans = []
        offset = 0
        for record in records:
            end = offset + len(record.text)
            spans.append((offset, end, record))
            offset = end + 1

        windows = []
        start = 0
        for end in self.ends(text, max_tokens):
            pieces = []
            for left, right, record in spans:
                if left >= end or right <= start:
                    continue
                part = text[max(left, start) : min(right, end)].strip()
                if part:
                    pieces.append(Record(record.index, record.speaker, part))
            windows.extend(pack(pieces, max_tokens))
            start = end
        if text[start:].strip():
            raise ValueError("chunker left text uncovered")
        return windows


def pack(pieces, budget):
    # Speaker prefixes count against the budget, including on split records.
    members = []
    parts = []
    for piece in pieces:
        rendered = unit_text(piece.speaker, piece.text)
        if parts and token_count(" ".join([*parts, rendered])) > budget:
            yield Window(tuple(members), " ".join(parts))
            members, parts = [], []
        if token_count(rendered) > budget:
            yield from _split_turn([piece], budget)
        else:
            members.append(piece.index)
            parts.append(rendered)
    if parts:
        yield Window(tuple(members), " ".join(parts))
