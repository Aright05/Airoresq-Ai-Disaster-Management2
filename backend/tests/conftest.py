"""Pytest fixtures for isolated temporary SQLite database and FastAPI TestClient."""

import sys
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.db.init_db import init_db
from app.db.session import create_app_engine, get_db
from app.main import create_app


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Path, None, None]:
    """Isolate media storage per test using tmp_path."""
    storage_path = tmp_path / "storage"
    storage_path.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("AERORESQ_STORAGE_DIR", storage_path.as_posix())
    get_settings.cache_clear()
    try:
        yield storage_path
    finally:
        get_settings.cache_clear()


@pytest.fixture()
def test_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    """Create an isolated temporary SQLite database engine per test."""
    db_file = tmp_path / "test_aeroresq.db"
    engine = create_app_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Provide a SQLAlchemy session bound to the temporary test database."""
    testing_session_local = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, class_=Session
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine: Engine) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated temporary database."""
    testing_session_local = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, class_=Session
    )

    def _override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    application = create_app()
    application.dependency_overrides[get_db] = _override_get_db

    with TestClient(application) as test_client:
        yield test_client

    application.dependency_overrides.clear()
