"""The mnv command line (IDX-001).

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""

import argparse
import sys
from pathlib import Path

from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, IndexBuildError, index_folder


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mnv", description="Local search over meeting transcripts"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    index_parser = subparsers.add_parser("index", help="build and save a BM25 index")
    index_parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)

    try:
        index = index_folder(args.folder, DEFAULT_INDEX_DIR)
    except IndexBuildError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1

    print(f"meetings: {index['num_meetings']}")
    print(f"chunks: {index['num_chunks']}")
    print(f"saved: {(DEFAULT_INDEX_DIR / INDEX_FILE).as_posix()}")
    return 0
