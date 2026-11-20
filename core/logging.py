"""Logging configuration helpers."""

from __future__ import annotations

import logging
import logging.config
from pathlib import Path

import yaml

from config.settings import settings
from core.paths import CONFIG_DIR


def configure_logging() -> None:
    """Configure logging from `config/logging.yaml` when available.

    Falls back to a basic stream handler when the YAML file is missing.
    """
    config_path = Path(CONFIG_DIR) / "logging.yaml"
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as handle:
            config = yaml.safe_load(handle)
        logging.config.dictConfig(config)
    else:
        logging.basicConfig(
            level=settings.log_level,
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        )
    logging.getLogger().setLevel(settings.log_level)
