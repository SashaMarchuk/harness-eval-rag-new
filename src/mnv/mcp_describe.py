"""Live collection discovery for the readable store scope."""

from collections.abc import Callable, Sequence
from contextlib import closing

import duckdb
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from mnv import mcp_query_safety as safety
from mnv.config import Config
from mnv.embeddings import LOCAL_EMBEDDERS
from mnv.find import FIND_TYPES, StoreRef
from mnv.mcp_query import schema_catalogue
from mnv.semantic import read_stored_embedder
from mnv.store import StoreError, open_store_reader


def register_describe(
    server: MCPServer,
    stores: Sequence[StoreRef] | Callable[[Context], Sequence[StoreRef]],
    config: Config | None,
    *,
    single_store: bool,
) -> None:
    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    def describe(ctx: Context) -> dict[str, object]:
        """List readable collections and the available query options."""
        collections = []
        result = {
            "collections": collections,
            "limits": {"max_results": config.limits.max_results if config else 50},
            "search": {
                "types": list(FIND_TYPES),
                "filters": ["collections", "types", "speaker", "date_from", "date_to"],
                "examples": [
                    {"query": "status page"},
                    {"query": "next steps", "types": ["meeting"], "limit": 3},
                    {"query": "follow up", "types": ["utterance"], "response_format": "detailed"},
                ],
            },
        }
        try:
            for ref in stores(ctx) if callable(stores) else stores:
                entry = config.collections.get(ref.collection) if config else None
                with closing(open_store_reader(ref.store_dir, guarded=True, mode=ref.mode, command="mnv build")) as connection:
                    embedder, alias = read_stored_embedder(connection)
                    count, start, end = connection.execute(
                        "SELECT count(*), min(date), max(date) FROM meetings"
                    ).fetchone()
                    collections.append({
                        "name": ref.collection,
                        "description": entry.description if entry else None,
                        "meeting_count": count,
                        "date_from": start,
                        "date_to": end,
                        "embedder": embedder,
                    })
                    if single_store and alias in LOCAL_EMBEDDERS:
                        schema = schema_catalogue(connection)
                        schema["limits"] = {
                            "max_statements": 1,
                            "statement_type": "SELECT",
                            "max_rows": safety.MAX_ROWS,
                            "max_output_chars": safety.MAX_OUTPUT_CHARS,
                            "timeout_seconds": safety.QUERY_TIMEOUT_SECONDS,
                            "max_embed_texts": safety.MAX_EMBED_TEXTS,
                            "max_embed_chars": safety.MAX_EMBED_CHARS,
                            "embed_text_must_be_constant": True,
                        }
                        result["schema"] = schema
        except (duckdb.Error, StoreError) as exc:
            raise ToolError("error: unable to read collection metadata") from exc
        return result
