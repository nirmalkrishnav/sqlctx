"""Load and validate the YAML configuration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

REQUIRED_FIELDS = {"dialect": str, "ddl_path": str}
DEFAULTS: dict[str, Any] = {"output_path": None, "log_level": "INFO"}


def load_config(path: str | Path = "config/config.yml") -> dict[str, Any]:
    """Read config.yml, validate required fields, and apply defaults."""
    cfg_path = Path(path)
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    if not isinstance(raw, dict):
        raise ValueError(f"Config root must be a mapping, got {type(raw).__name__}")

    for key, expected_type in REQUIRED_FIELDS.items():
        if key not in raw:
            raise ValueError(f"Missing required config field: '{key}'")
        if not isinstance(raw[key], expected_type):
            raise ValueError(
                f"Config field '{key}' must be {expected_type.__name__}, "
                f"got {type(raw[key]).__name__}"
            )

    cfg = {**DEFAULTS, **raw}
    _configure_logging(cfg["log_level"])
    return cfg


def _configure_logging(level: str) -> None:
    level_value = getattr(logging, str(level).upper(), logging.INFO)
    logging.basicConfig(
        level=level_value,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
