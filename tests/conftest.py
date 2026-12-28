import os

os.environ["PHISHING_LIST_REFRESH_HOURS"] = "0"  # tests never use the network

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.engine import Engine


@pytest.fixture(scope="session")
def engine() -> Engine:
    return Engine()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_path=tmp_path / "test.db",
        history_hours=24,
        secure_cookies=False,
        list_refresh_hours=0,
    )


@pytest.fixture
def client(settings: Settings, engine: Engine):
    with TestClient(create_app(settings, engine)) as test_client:
        yield test_client
