import pytest

from src import config
from src.build_db import build
from tests.fixtures import write_csvs


@pytest.fixture(autouse=True)
def temporary_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "delivery.db"
    build(write_csvs(tmp_path / "raw"), path)
    return path
