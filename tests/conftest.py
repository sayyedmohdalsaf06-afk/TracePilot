"""Isolate API tests from the developer's configured database."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "test.db"))
    from tracepilot import main
    engine = create_engine("sqlite:///" + str(tmp_path / "test.db"),
                           connect_args={"check_same_thread": False})
    monkeypatch.setattr(main, "Session", sessionmaker(engine))
    main.Base.metadata.create_all(engine)
    try:
        with TestClient(main.app) as client:
            yield client
    finally:
        engine.dispose()
