from candidates.embeddings.static import StaticAdapter

PACKAGES = {}


class Adapter(StaticAdapter):
    model = "minishlab/potion-retrieval-32M"
    revision = "6fc8051fab2a1e0ee76689cf08c853792ac285e7"
