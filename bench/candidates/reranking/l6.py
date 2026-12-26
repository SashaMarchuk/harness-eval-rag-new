from candidates.reranking.minilm import MiniLM

PACKAGES = {"torch": "torch", "transformers": "transformers"}


class Adapter(MiniLM):
    depth = "L6"
    revision = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
