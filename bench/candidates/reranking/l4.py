from candidates.reranking.minilm import MiniLM

PACKAGES = {"torch": "torch", "transformers": "transformers"}


class Adapter(MiniLM):
    depth = "L4"
    revision = "777b2f369bc1c2f850df8bd367ed1654bda4497b"
