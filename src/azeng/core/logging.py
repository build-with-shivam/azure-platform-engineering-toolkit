"""Logging configuration."""

from __future__ import annotations

import logging
import os


def configure_logging() -> logging.Logger:
    """Configure one package logger without interfering with host applications."""
    level_name = os.getenv("AZENG_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logger = logging.getLogger("azeng")
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s - %(message)s"))
        logger.addHandler(handler)

    return logger
