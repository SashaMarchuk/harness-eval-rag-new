from candidates.reranking.minilm import MiniLM

PACKAGES = {"torch": "torch", "transformers": "transformers"}


class Adapter(MiniLM):
    depth = "L2"
    revision = "1b5cd67b15209f24824c50370e0397743aa9b787"
