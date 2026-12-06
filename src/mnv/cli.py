"""The mnv command line (IDX-001, SRCH-001).

Requirement text: openspec/changes/add-search-core/specs/index/spec.md (index)
and openspec/changes/add-search-core/specs/search/spec.md (search).
"""

import argparse
import sys
from pathlib import Path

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
    args = parser.parse_args(argv)

    if args.command == "search":
        return _run_search(args)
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
