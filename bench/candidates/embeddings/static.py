from functools import cached_property
from unittest.mock import patch

from mnv import semantic, store
from mnv.embeddings import Model2VecEmbedder

from .current import Adapter as Current

PACKAGES = {}


class Encoder(Model2VecEmbedder):
    def __init__(self, model, revision):
        import huggingface_hub
        from model2vec import StaticModel

        self.name = f"model2vec:{model}@{revision}"
        path = huggingface_hub.snapshot_download(
            repo_id=model, revision=revision, local_files_only=True,
            allow_patterns=["config.json", "model.safetensors", "tokenizer.json"],
        )
        self._model = StaticModel.from_pretrained(path, force_download=False)
        self.dimension = self._model.dim


class StaticAdapter(Current):
    @cached_property
    def encoder(self):
        return Encoder(self.model, self.revision)

    def build(self, meetings, index):
        encoder = self.encoder
        with (
            patch.object(store, "select_embedder", return_value=("model2vec", encoder)),
            patch.object(store, "get_embedder", return_value=encoder),
        ):
            super().build(meetings, index)
        self.name = encoder.name

    def query(self, text):
        with (
            patch.dict(semantic._BACKENDS, {self.name: "model2vec"}),
            patch.object(semantic, "get_embedder", return_value=self.encoder),
        ):
            return super().query(text)
