"""
Centralized logging configuration for agent-os.

Usage:
    from src.utils.logging import get_logger
    logger = get_logger(__name__)
"""

import logging
import os


def get_logger(name: str) -> logging.Logger:
    """
    Returns a logger with a standardized formatter.
    Format: %(asctime)s %(levelname)s %(name)s %(message)s

    Multiple calls with the same name return the same logger instance
    (standard Python logging behaviour), so handlers are only added once.
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        level = os.getenv("LOG_LEVEL", "INFO").upper()
        logger.setLevel(getattr(logging, level, logging.INFO))

        handler = logging.StreamHandler()
        handler.setLevel(getattr(logging, level, logging.INFO))

        fmt = logging.Formatter(
            "%(asctime)s %(levelname)-8s %(name)s  %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(fmt)
        logger.addHandler(handler)
        logger.propagate = False  # Avoid duplicate logs from root logger

    return logger
