from candidates.embeddings.static import StaticAdapter

PACKAGES = {}


class Adapter(StaticAdapter):
    model = "minishlab/potion-multilingual-128M"
    revision = "73908c3438cf03b6a01bcb9611d62b23d0726f08"
