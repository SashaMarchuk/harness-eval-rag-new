from candidates.chunking.common import Alternative

PACKAGES = {"pysbd": "pysbd==0.3.4"}


class Adapter(Alternative):
    def ends(self, text, budget):
        import pysbd

        segmenter = pysbd.Segmenter(language="en", clean=False, char_span=True)
        return [span.end for span in segmenter.segment(text)]
