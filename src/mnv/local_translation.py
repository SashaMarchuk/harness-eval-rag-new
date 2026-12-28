"""Pinned identity for the local translator."""

from functools import cache

from mnv.diagnostics import Diagnostic
from mnv.providers import ProviderError

LOCAL_MODEL_ID = "Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa"
LOCAL_REVISION = "6b03579ab477751c0642fa61cdc57a56bdfce2a1"

SUPPORTED = frozenset({"es", "fr", "de", "uk"})


def check_runtime():
    try:
        import sentencepiece  # noqa: F401
        import torch  # noqa: F401
        from transformers import MarianMTModel, MarianTokenizer  # noqa: F401
    except ImportError:
        raise ProviderError(Diagnostic(
            "local translation needs the translate extra. Run uv sync --extra translate "
            "or set language.mode: multilingual"
        )) from None


@cache
def load_model():
    check_runtime()
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    options = {"revision": LOCAL_REVISION, "trust_remote_code": False}
    tokenizer = MarianTokenizer.from_pretrained(LOCAL_MODEL_ID, **options)
    model = MarianMTModel.from_pretrained(LOCAL_MODEL_ID, **options).cpu().eval()

    @torch.inference_mode()
    def translate(text):
        tokens = tokenizer(">>eng<< " + text, return_tensors="pt")
        output = model.generate(**tokens, num_beams=1, do_sample=False, max_new_tokens=256)
        return tokenizer.decode(output[0], skip_special_tokens=True)

    return translate
