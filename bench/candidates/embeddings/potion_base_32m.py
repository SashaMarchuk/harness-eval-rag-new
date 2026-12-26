from candidates.embeddings.static import StaticAdapter

PACKAGES = {}


class Adapter(StaticAdapter):
    model = "minishlab/potion-base-32M"
    revision = "1e5a03f8eeb2c98b928fbbd846f22f816360919f"
