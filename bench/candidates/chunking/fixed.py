from candidates.chunking.common import Alternative

from mnv.windows import token_count

PACKAGES = {"semchunk": "semchunk==4.1.1"}


class Adapter(Alternative):
    def ends(self, text, budget):
        import semchunk

        _, offsets = semchunk.chunk(
            text, chunk_size=budget, token_counter=token_count, offsets=True
        )
        return [end for _, end in offsets]
