from candidates.embeddings.current import Adapter as RetrievalAdapter

from mnv.ingest import parse_transcript_bytes

PACKAGES = {}
FORMATS = {"vtt", "srt"}
parse = parse_transcript_bytes


class Adapter(RetrievalAdapter):
    pass
