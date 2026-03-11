from __future__ import annotations

import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def test_db_url(tmp_path: Path) -> str:
    return f"sqlite+pysqlite:///{tmp_path / 'test.db'}"


@pytest.fixture(autouse=True)
def configure_test_environment(monkeypatch: pytest.MonkeyPatch, test_db_url: str):
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/15")
    monkeypatch.setenv("ALLOW_PRIVATE_TARGETS", "true")
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:3000"]')

    import perfscope.db
    import perfscope.settings

    perfscope.settings.get_settings.cache_clear()
    perfscope.db.get_engine.cache_clear()
    perfscope.db.get_session_factory.cache_clear()

    import perfscope.models

    engine = perfscope.db.get_engine()
    perfscope.models.Base.metadata.create_all(bind=engine)

    yield

    perfscope.models.Base.metadata.drop_all(bind=engine)
    perfscope.db.get_engine.cache_clear()
    perfscope.db.get_session_factory.cache_clear()
    perfscope.settings.get_settings.cache_clear()


@pytest.fixture
def app_module():
    import perfscope.settings

    perfscope.settings.get_settings.cache_clear()

    module = importlib.import_module("app.main")
    module = importlib.reload(module)

    yield module


@pytest.fixture
def client(app_module):
    with TestClient(app_module.app) as c:
        yield c
