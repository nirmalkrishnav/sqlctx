"""In-memory store with helper queries over the normalized schema."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


class SchemaStore:
    def __init__(self, schema: dict[str, Any]):
        self._schema = schema
        self._tables: dict[str, dict[str, Any]] = schema.get("tables", {})
        self._relationships: list[dict[str, str]] = schema.get("relationships", [])
        # case-insensitive lookup index: lower -> [canonical keys]
        self._lower_index: dict[str, list[str]] = {}
        for key in self._tables:
            self._lower_index.setdefault(key.lower(), []).append(key)
            short = key.split(".")[-1].lower()
            if short != key.lower():
                self._lower_index.setdefault(short, []).append(key)

    # ---------- lookups ----------
    def list_tables(self) -> list[str]:
        return sorted(self._tables.keys())

    def _resolve(self, table: str) -> tuple[str | None, list[str]]:
        candidates = self._lower_index.get((table or "").lower(), [])
        # de-dup while preserving order
        seen: set[str] = set()
        unique = [c for c in candidates if not (c in seen or seen.add(c))]
        if len(unique) == 1:
            return unique[0], unique
        return None, unique

    def get_columns(self, table: str) -> dict[str, Any]:
        key, candidates = self._resolve(table)
        if key is None:
            if not candidates:
                return {"error": f"Unknown table: {table}"}
            return {
                "error": f"Ambiguous table name: {table}",
                "candidates": candidates,
            }
        return {"table": key, "columns": self._tables[key]["columns"]}

    def get_relationships(self, table: str) -> dict[str, Any]:
        key, candidates = self._resolve(table)
        if key is None:
            if not candidates:
                return {"error": f"Unknown table: {table}"}
            return {
                "error": f"Ambiguous table name: {table}",
                "candidates": candidates,
            }
        outgoing = [r for r in self._relationships if r["from_table"] == key]
        incoming = [
            r
            for r in self._relationships
            if r["to_table"].lower() in (key.lower(), key.split(".")[-1].lower())
        ]
        return {"table": key, "outgoing": outgoing, "incoming": incoming}

    # ---------- export ----------
    def to_json(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self._schema, indent=2), encoding="utf-8")
        log.info("Exported normalized schema to %s", out)

    @property
    def schema(self) -> dict[str, Any]:
        return self._schema
