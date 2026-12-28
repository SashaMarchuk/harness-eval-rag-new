"""Pinned identity for the local translator."""

import re
from functools import cache

from mnv.diagnostics import Diagnostic
from mnv.providers import ProviderError

ADAPTER_VERSION = 2
LOCAL_MODEL_ID = "Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa"
LOCAL_REVISION = "6b03579ab477751c0642fa61cdc57a56bdfce2a1"

# Pinned model card (language metadata and Source Language(s)) intersected
# with py3langid classes. Norwegian is "no" ("nor" in the source list).
SUPPORTED = frozenset({
    "af", "an", "as", "be", "bg", "bn", "br", "bs", "ca", "cs", "cy",
    "da", "de", "el", "es", "ext", "fa", "fo", "fr", "fy", "ga", "gcf",
    "gd", "gl", "grc", "gu", "hi", "hr", "ht", "hy", "is", "it", "ku",
    "la", "lb", "lij", "lt", "lv", "mk", "mr", "ne", "nl", "nn", "no",
    "oc", "or", "pa", "pcm", "pl", "ps", "pt", "ro", "ru", "sa", "sdh",
    "si", "sk", "sl", "sq", "sr", "sv", "tg", "uk", "ur", "vec", "wa",
})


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


def pieces(text):
    for span in re.split(r"(?<=[.!?…．。！？])(?=[^.!?…．。！？])|[\r\n]+", text):
        words = span.split()
        start = 0
        while len(words) - start > 40:
            end = start + 40
            for index in range(end - 1, start + 19, -1):
                if words[index].endswith((",", ";", ":")):
                    end = index + 1
                    break
            yield " ".join(words[start:end])
            start = end
        if start < len(words):
            yield " ".join(words[start:])


@cache
def load_model():
    check_runtime()
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    options = {"revision": LOCAL_REVISION, "trust_remote_code": False}
    tokenizer = MarianTokenizer.from_pretrained(LOCAL_MODEL_ID, **options)
    model = MarianMTModel.from_pretrained(LOCAL_MODEL_ID, **options).cpu().eval()
    # Marian starts with one decoder token. Use a single limit for 256 new tokens.
    model.generation_config.max_new_tokens = None
    model.generation_config.max_length = 257

    @torch.inference_mode()
    def translate(text):
        return " ".join(translate_piece(piece) for piece in pieces(text))

    def translate_piece(text):
        tokens = tokenizer(">>eng<< " + text, return_tensors="pt")
        if tokens["input_ids"].shape[-1] > model.config.max_position_embeddings:
            raise ProviderError(Diagnostic("utterance exceeds the local translator input limit"))
        output = model.generate(
            **tokens, num_beams=1, do_sample=False, forced_eos_token_id=None
        )[0]
        if len(output) >= model.generation_config.max_length and output[-1] != model.generation_config.eos_token_id:
            raise ProviderError(Diagnostic("local translation reached the output limit"))
        reply = tokenizer.decode(output, skip_special_tokens=True).strip()
        if not reply or len(reply) > 5 * len(text) + 200:
            raise ProviderError(Diagnostic("invalid local translation piece"))
        return reply

    return translate
