"""Private line-oriented worker for one MCP query's store embedder."""

import json
import sys
from contextlib import redirect_stdout

from mnv.embeddings import ModelLoadError, get_embedder


def main(alias):
    output = sys.stdout
    with redirect_stdout(sys.stderr):
        try:
            backend = get_embedder(alias)
            for line in sys.stdin:
                vector = backend.embed([json.loads(line)])[0].tolist()
                print(json.dumps(vector), file=output, flush=True)
        except ModelLoadError as exc:
            print(json.dumps(str(exc)), file=output, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
