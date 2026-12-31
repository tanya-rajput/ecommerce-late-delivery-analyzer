"""One logging setup for the whole project. Never log keys, IDs or data rows."""
import logging
import os
from logging.handlers import RotatingFileHandler

from src import config


def setup_logging():
    logger = logging.getLogger("delivery")
    if logger.handlers:  # already set up
        return logger
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(level if level in ("DEBUG", "INFO", "WARNING", "ERROR") else "INFO")
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    handlers = [logging.StreamHandler()]
    try:
        config.LOG_DIR.mkdir(exist_ok=True)
        handlers.append(RotatingFileHandler(config.LOG_DIR / "app.log", maxBytes=1_000_000,
                                            backupCount=3, encoding="utf-8"))
    except OSError:
        pass  # read-only folder: console only
    for handler in handlers:
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    return logger
