"""Pinned identity for the local translator."""

import re
import warnings
from contextlib import contextmanager
from functools import cache
from threading import Lock

from mnv.diagnostics import Diagnostic
from mnv.extras import install_command
from mnv.providers import ProviderError
from mnv.read_budget import current_budget

ADAPTER_VERSION = 3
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


class MissingExtra(ProviderError):
    """The optional translation dependencies are unavailable."""


def check_runtime():
    try:
        import sentencepiece  # noqa: F401
        import torch  # noqa: F401
        from transformers import MarianMTModel, MarianTokenizer  # noqa: F401
    except ImportError:
        raise MissingExtra(Diagnostic(
            "local translation needs the translate extra. Run {} or set language.mode: multilingual",
            install_command("translate"),
        )) from None


def pieces(text):
    for span in re.split(r"(?<=[.!?…])(?=\s|$)|(?<=[．。！？])(?=[^．。！？])|[\r\n]+", text):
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


_model_lock = Lock()


@contextmanager
def _model_access():
    budget = current_budget.get()
    if not _model_lock.acquire(timeout=budget.remaining() if budget else -1):
        raise TimeoutError
    try:
        if budget:
            budget.remaining()
        yield
    finally:
        _model_lock.release()
        if budget:
            budget.remaining()


def load_model():
    with _model_access():
        return _load_model()


@cache
def _load_model():
    check_runtime()
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    options = {"revision": LOCAL_REVISION, "trust_remote_code": False}
    if current_budget.get() is not None:
        options["local_files_only"] = True
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r"^Recommended: pip install sacremoses\.$")
        tokenizer = MarianTokenizer.from_pretrained(LOCAL_MODEL_ID, **options)
    model = MarianMTModel.from_pretrained(LOCAL_MODEL_ID, **options).cpu().eval()
    # Marian starts with one decoder token. Use a single limit for 256 new tokens.
    model.generation_config.max_new_tokens = None
    model.generation_config.max_length = 257

    def batch(texts):
        with _model_access():
            return run_batch(texts)

    @torch.inference_mode()
    def run_batch(texts):
        inputs = [">>eng<< " + text for text in texts]
        tokens = tokenizer(inputs, padding=True, return_tensors="pt")
        lengths = tokens["attention_mask"].sum(dim=1).tolist()
        limit = model.config.max_position_embeddings
        valid = [index for index, length in enumerate(lengths) if length <= limit]
        replies = [None] * len(texts)
        if not valid:
            return replies
        if len(valid) < len(texts):
            width = max(lengths[index] for index in valid)
            tokens = {key: value[valid, :width] for key, value in tokens.items()}
        outputs = model.generate(
            **tokens, num_beams=1, do_sample=False, forced_eos_token_id=None
        )
        for index, output in zip(valid, outputs, strict=True):
            if (len(output) >= model.generation_config.max_length
                    and model.generation_config.eos_token_id not in output[1:]):
                continue
            reply = tokenizer.decode(output, skip_special_tokens=True).strip()
            if reply and len(reply) <= 5 * len(texts[index]) + 200:
                replies[index] = reply
        return replies

    def translate(text):
        replies = [batch([piece])[0] for piece in pieces(text)]
        if None in replies:
            raise ProviderError(Diagnostic("invalid local translation piece"))
        return " ".join(replies)

    translate.batch = batch
    return translate
