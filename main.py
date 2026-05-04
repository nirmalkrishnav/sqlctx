"""sqlctx entrypoint: parse DDL files and serve them over MCP (stdio)."""
from __future__ import annotations

import argparse
import logging
import sys

from src.config_loader import load_config
from src.ddl_loader import load_ddl_files
from src.mcp_server import build_server
from src.normalizer import normalize
from src.parser import parse_ddl
from src.schema_store import SchemaStore

log = logging.getLogger("sqlctx")


def build_store(config_path: str) -> tuple[SchemaStore, dict]:
    cfg = load_config(config_path)
    files = load_ddl_files(cfg["ddl_path"])
    parsed = parse_ddl(files, cfg["dialect"])
    schema = normalize(parsed)
    store = SchemaStore(schema)
    log.info(
        "Loaded %d table(s), %d relationship(s)",
        len(store.list_tables()),
        len(schema["relationships"]),
    )
    return store, cfg


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="sqlctx — offline DDL schema MCP server")
    ap.add_argument("--config", default="config/config.yml", help="Path to config.yml")
    ap.add_argument(
        "--export",
        default=None,
        help="If set, write normalized schema JSON to this path (overrides config output_path).",
    )
    ap.add_argument(
        "--no-serve",
        action="store_true",
        help="Build the schema (and optionally export) but do not start the MCP server.",
    )
    ap.add_argument(
        "--transport",
        choices=["stdio", "streamable-http", "sse"],
        default="stdio",
        help="MCP transport (default: stdio).",
    )
    ap.add_argument("--host", default="127.0.0.1", help="Host for HTTP transports.")
    ap.add_argument("--port", type=int, default=8000, help="Port for HTTP transports.")
    args = ap.parse_args(argv)

    store, cfg = build_store(args.config)

    export_path = args.export or cfg.get("output_path")
    if export_path:
        store.to_json(export_path)

    if args.no_serve:
        return 0

    def _reload() -> SchemaStore:
        new_store, _ = build_store(args.config)
        return new_store

    server = build_server(store, reload_fn=_reload, host=args.host, port=args.port)
    if args.transport == "stdio":
        log.info("Starting MCP server on stdio transport (no TCP port)")
    else:
        path = "/mcp" if args.transport == "streamable-http" else "/sse"
        log.info(
            "Starting MCP server on %s transport at http://%s:%d%s",
            args.transport,
            args.host,
            args.port,
            path,
        )
    server.run(transport=args.transport)
    return 0


if __name__ == "__main__":
    sys.exit(main())
