import json
import socketserver
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from candidates.reranking.common import Baseline
from candidates.reranking.proxy import relevance

from mnv.config import RoleConfig
from mnv.embeddings import Model2VecEmbedder

PACKAGES = {}


class Adapter(Baseline):
    def build(self, meetings, index):
        self.model = Model2VecEmbedder(local_files_only=True, quiet=True)
        super().build(meetings, index)

    def rank(self, text, hits):
        if not hits:
            return []

        class Scorer(socketserver.StreamRequestHandler):
            def handle(request):
                score = relevance(self.model, *json.load(request.rfile))
                request.wfile.write(json.dumps({"p_yes": score}).encode())

        # Keep one cached model in the runner while the provider starts a command per hit.
        with TemporaryDirectory(dir="/tmp") as directory:
            path = str(Path(directory) / "score")
            argv = [sys.executable, str(Path(__file__).with_name("proxy.py").resolve()),
                    path, "{schema}"]
            config = replace(
                self.config,
                models={**self.config.models, "classify": RoleConfig("command", {"argv": argv})},
                answer=replace(self.config.answer, rerank="classify"),
            )
            from mnv.answer import _rank

            with socketserver.UnixStreamServer(path, Scorer) as server:
                thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.001})
                thread.start()
                try:
                    return _rank(config, text, hits)[0]
                finally:
                    server.shutdown()
                    thread.join()
