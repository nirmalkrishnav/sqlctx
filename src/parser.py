"""Wrap simple-ddl-parser with dialect mapping and per-file error isolation."""
from __future__ import annotations

import logging
from typing import Any

from simple_ddl_parser import DDLParser

log = logging.getLogger(__name__)

# Map user-friendly dialect names to simple-ddl-parser output_mode values.
DIALECT_MAP = {
    "oracle": "oracle",
    "mysql": "mysql",
    "mssql": "mssql",
    "tsql": "mssql",
    "postgres": "postgres",
    "postgresql": "postgres",
    "snowflake": "snowflake",
    "bigquery": "bigquery",
    "redshift": "redshift",
    "hql": "hql",
    "hive": "hql",
    "spark_sql": "spark_sql",
    "sparksql": "spark_sql",
    "sqlite": "sqlite",
    "ibm_db2": "ibm_db2",
    "db2": "ibm_db2",
    "databricks": "databricks",
    "sql": "sql",
}


def resolve_output_mode(dialect: str) -> str:
    key = (dialect or "").strip().lower()
    if key not in DIALECT_MAP:
        log.warning("Unknown dialect '%s', falling back to generic 'sql'", dialect)
        return "sql"
    return DIALECT_MAP[key]


def parse_ddl(files: list[tuple[str, str]], dialect: str) -> list[dict[str, Any]]:
    """Parse each DDL file individually and return a merged list of table dicts."""
    output_mode = resolve_output_mode(dialect)
    all_tables: list[dict[str, Any]] = []

    for rel_path, sql_text in files:
        try:
            parsed = DDLParser(
                sql_text,
                silent=True,
                normalize_names=True,
            ).run(output_mode=output_mode, group_by_type=True)
        except Exception as exc:  # parser may throw on truly malformed input
            log.warning("Failed to parse %s: %s", rel_path, exc)
            continue

        tables = (parsed or {}).get("tables", []) if isinstance(parsed, dict) else []
        if not tables:
            log.info("No tables found in %s", rel_path)
            continue

        log.info("Parsed %d table(s) from %s", len(tables), rel_path)
        all_tables.extend(tables)

    return all_tables
