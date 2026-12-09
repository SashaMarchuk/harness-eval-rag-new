"""Factory for the local meeting retrieval MCP server."""

from pathlib import Path

from mcp.server.mcpserver import MCPServer


def create_server(store_dir: Path) -> MCPServer:
    """Create the server for a store directory before starting its transport."""
    return MCPServer("mnv")
