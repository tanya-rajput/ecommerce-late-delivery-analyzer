import logging

from src import config
from src.logging_setup import setup_logging


def test_log_file_and_single_setup(tmp_path, monkeypatch):
    logger = logging.getLogger("delivery")
    old = logger.handlers[:]
    logger.handlers.clear()
    try:
        monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
        first = setup_logging()
        first.warning("hello")
        assert len(setup_logging().handlers) == 2  # not added twice
        assert "hello" in (tmp_path / "logs" / "app.log").read_text()
    finally:
        for handler in logger.handlers:
            handler.close()
        logger.handlers[:] = old
