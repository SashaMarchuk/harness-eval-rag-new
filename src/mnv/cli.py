"""The mnv command line (IDX-001, SRCH-001).

Requirement text: openspec/specs/index/spec.md (index)
and openspec/specs/search/spec.md (search).

mnv serve (ticket 29) runs the web app from mnv.api; its pages and API are specified in
openspec/changes/add-web-ui/specs/.
"""

import argparse
import sys
from pathlib import Path

import uvicorn

from mnv.api import create_app
from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, IndexBuildError, index_folder
from mnv.search import NO_MATCH_MESSAGE, SearchError, format_hit, load_index, search


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mnv", description="Local search over meeting transcripts"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    index_parser = subparsers.add_parser("index", help="build and save a BM25 index")
    index_parser.add_argument("folder", type=Path)
    search_parser = subparsers.add_parser("search", help="search the saved index")
    search_parser.add_argument("query", help="words to search for")
    serve_parser = subparsers.add_parser("serve", help="run the web app on this machine")
    serve_parser.add_argument(
        "--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)"
    )
    serve_parser.add_argument(
        "--port", type=int, default=8000, help="port to listen on (default: 8000)"
    )
    args = parser.parse_args(argv)

    if args.command == "search":
        return _run_search(args)
    if args.command == "serve":
        if not args.host:
            serve_parser.error("--host must not be empty")
        if not 0 <= args.port <= 65535:
            serve_parser.error("--port must be between 0 and 65535")
        return _run_serve(args)
    return _run_index(args)


def _run_index(args) -> int:
    try:
        index = index_folder(args.folder, DEFAULT_INDEX_DIR)
    except IndexBuildError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1

    print(f"meetings: {index['num_meetings']}")
    print(f"chunks: {index['num_chunks']}")
    print(f"saved: {(DEFAULT_INDEX_DIR / INDEX_FILE).as_posix()}")
    return 0


def _run_search(args) -> int:
    try:
        hits = search(load_index(DEFAULT_INDEX_DIR), args.query)
    except SearchError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1

    if not hits:
        print(NO_MATCH_MESSAGE)
        return 0
    for rank, hit in enumerate(hits, start=1):
        print(format_hit(rank, hit))
    return 0


def _run_serve(args) -> int:
    uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port, workers=1)
    return 0
