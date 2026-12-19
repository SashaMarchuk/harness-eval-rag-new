"""Private line-oriented worker for one MCP query's store embedder."""

import json
import sys
from contextlib import redirect_stdout

from mnv.config import RoleConfig
from mnv.embeddings import ModelLoadError, get_embedder
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import ProviderError
from mnv.semantic import load_openai_store_embedder
from mnv.store import StoreError


def main(alias):
    output = sys.stdout
    backend = None
    with redirect_stdout(sys.stderr):
        try:
            if alias == "openai":
                setup = json.loads(sys.stdin.readline())
                role = RoleConfig("openai", setup["options"])
                backend = load_openai_store_embedder(
                    setup["name"], setup["dimension"], role, prefixes=setup["prefixes"],
                )
            else:
                backend = get_embedder(alias)
            for line in sys.stdin:
                vector = backend.embed_query(json.loads(line)).tolist()
                print(json.dumps(vector), file=output, flush=True)
        except (ModelLoadError, ProviderError, StoreError) as exc:
            print(json.dumps(str(exc)), file=output, flush=True)
        finally:
            if isinstance(backend, OpenAIEmbedder):
                backend.close()


if __name__ == "__main__":
    main(sys.argv[1])
