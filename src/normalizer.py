"""Normalize parser output into the canonical schema model."""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


def _table_key(parsed_table: dict[str, Any]) -> str:
    name = parsed_table.get("table_name") or ""
    schema = parsed_table.get("schema")
    if schema:
        return f"{schema}.{name}"
    return name


def _format_type(col: dict[str, Any]) -> str:
    type_str = (col.get("type") or "").strip()
    size = col.get("size")
    if size in (None, "", []):
        return type_str
    if isinstance(size, (list, tuple)):
        return f"{type_str}({','.join(str(s) for s in size)})"
    return f"{type_str}({size})"


def _extract_fk(col: dict[str, Any]) -> dict[str, str] | None:
    refs = col.get("references")
    if not refs or not isinstance(refs, dict):
        return None
    ref_table = refs.get("table")
    ref_column = refs.get("column")
    if not ref_table or not ref_column:
        return None
    fk: dict[str, str] = {"table": ref_table, "column": ref_column}
    if refs.get("schema"):
        fk["schema"] = refs["schema"]
    return fk


def normalize(parsed_tables: list[dict[str, Any]]) -> dict[str, Any]:
    """Convert parser table dicts into {tables: {...}, relationships: [...]}."""
    tables: dict[str, dict[str, Any]] = {}
    relationships: list[dict[str, str]] = []

    for ptable in parsed_tables:
        if not isinstance(ptable, dict) or not ptable.get("table_name"):
            continue
        key = _table_key(ptable)
        pk_cols = set(ptable.get("primary_key") or [])
        columns: dict[str, dict[str, Any]] = {}

        for col in ptable.get("columns") or []:
            if not isinstance(col, dict):
                continue
            cname = col.get("name")
            if not cname:
                continue
            fk = _extract_fk(col)
            columns[cname] = {
                "type": _format_type(col),
                "nullable": bool(col.get("nullable", True)),
                "pk": cname in pk_cols,
                "fk": fk,
            }
            if fk:
                relationships.append(
                    {
                        "from_table": key,
                        "from_column": cname,
                        "to_table": fk["table"],
                        "to_column": fk["column"],
                    }
                )

        tables[key] = {"columns": columns}
        log.debug("Normalized table %s with %d columns", key, len(columns))

    return {"tables": tables, "relationships": relationships}
