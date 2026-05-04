"""Recursively discover and read .sql files from a directory."""
from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)


def load_ddl_files(ddl_path: str | Path) -> list[tuple[str, str]]:
    """Return a list of (relative_path, sql_text) for every .sql file found.

    Files that fail to read are logged and skipped so a single bad file
    does not abort the batch.
    """
    root = Path(ddl_path)
    if not root.exists():
        raise FileNotFoundError(f"DDL path does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"DDL path is not a directory: {root}")

    results: list[tuple[str, str]] = []
    for sql_file in sorted(root.rglob("*.sql")):
        try:
            text = sql_file.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            log.warning("Skipping unreadable file %s: %s", sql_file, exc)
            continue
        rel = str(sql_file.relative_to(root))
        results.append((rel, text))
        log.info("Loaded DDL file: %s (%d chars)", rel, len(text))

    if not results:
        log.warning("No .sql files found under %s", root)
    return results
