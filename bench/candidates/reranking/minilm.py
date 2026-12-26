import math
import os
from pathlib import Path

from candidates.reranking.common import Pool


class MiniLM(Pool):
    def build(self, meetings, index):
        path = Path(os.environ["HF_HUB_CACHE"]) / (
            f"models--cross-encoder--ms-marco-MiniLM-{self.depth}-v2"
        ) / "snapshots" / self.revision
        for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors"):
            if not (path / name).is_file():
                raise FileNotFoundError(f"Missing {self.depth} {self.revision} {name}")

        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        torch.set_num_threads(1)
        options = {"local_files_only": True, "trust_remote_code": False}
        self.tokenizer = AutoTokenizer.from_pretrained(path, **options)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            path, use_safetensors=True, **options
        ).cpu().eval()
        super().build(meetings, index)

    def scores(self, text, hits):
        import torch

        inputs = self.tokenizer(
            [text] * len(hits), [hit.text for hit in hits],
            max_length=512, padding=True, truncation=True, return_tensors="pt",
        )
        with torch.inference_mode():
            return self.model(**inputs).logits.squeeze(-1).tolist()

    def rank(self, text, hits):
        if not hits:
            return []
        scores = self.scores(text, hits)
        if len(scores) != len(hits) or not all(map(math.isfinite, scores)):
            raise ValueError("expected one finite score per hit")
        order = sorted(range(len(hits)), key=scores.__getitem__, reverse=True)
        return [hits[i] for i in order]
