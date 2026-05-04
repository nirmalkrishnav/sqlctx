"""FastMCP server exposing read-only schema query tools."""
from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from .schema_store import SchemaStore

log = logging.getLogger(__name__)


def build_server(
    store: SchemaStore,
    reload_fn=None,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> FastMCP:
    """Create a FastMCP instance bound to the given SchemaStore.

    Pass an optional `reload_fn` (no-arg callable returning a new SchemaStore)
    to enable the `reload_schema` tool. `host` and `port` are only used when
    the server is started with an HTTP-based transport.
    """
    mcp = FastMCP("sqlctx", host=host, port=port)
    state = {"store": store}

    @mcp.tool()
    def list_tables() -> list[str]:
        """List all tables discovered from the parsed DDL."""
        return state["store"].list_tables()

    @mcp.tool()
    def get_columns(table: str) -> dict[str, Any]:
        """Get the columns (type, nullable, pk, fk) for a table."""
        return state["store"].get_columns(table)

    @mcp.tool()
    def get_relationships(table: str) -> dict[str, Any]:
        """Get incoming and outgoing foreign-key relationships for a table."""
        return state["store"].get_relationships(table)

    if reload_fn is not None:
        @mcp.tool()
        def reload_schema() -> dict[str, Any]:
            """Re-parse the DDL files and refresh the in-memory schema."""
            new_store = reload_fn()
            state["store"] = new_store
            return {
                "status": "ok",
                "table_count": len(new_store.list_tables()),
            }

    return mcp
