"""SQLAlchemy engine, SQLite PRAGMA configuration, and session management."""

from pathlib import Path
from typing import Generator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _configure_sqlite_engine(engine: Engine) -> None:
    """Register SQLite connection pragmas for foreign keys and WAL mode."""

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()


def create_app_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy engine for SQLite or compatible backends."""
    url_str = database_url or get_settings().database_url
    url = make_url(url_str)
    connect_args = {}

    if url.drivername.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if url.database and url.database != ":memory:":
            db_path = Path(url.database)
            if not db_path.is_absolute():
                backend_root = Path(__file__).resolve().parents[2]
                db_path = backend_root / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
            url_str = f"sqlite:///{db_path.as_posix()}"

    created_engine = create_engine(url_str, connect_args=connect_args, future=True)
    if url.drivername.startswith("sqlite"):
        _configure_sqlite_engine(created_engine)
    return created_engine


engine = create_app_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session per FastAPI request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
