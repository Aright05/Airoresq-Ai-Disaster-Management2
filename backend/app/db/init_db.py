"""Database initialization and safe additive schema migration helper."""

from sqlalchemy import Engine, inspect, text

from app.db.base import Base
from app.db.session import engine as default_engine
import app.models  # noqa: F401  Ensure all ORM models are registered on Base.metadata


_SAFE_ADDITIVE_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "uploaded_media": [
        ("mime_type", "VARCHAR(100)"),
        ("sha256_checksum", "VARCHAR(64)"),
        ("total_frames", "INTEGER"),
        ("video_codec", "VARCHAR(50)"),
        ("camera_info", "VARCHAR(200)"),
        ("exif_timestamp", "DATETIME"),
    ],
    "detection_locations": [
        ("heading_degrees", "FLOAT"),
    ],
}


def _apply_safe_sqlite_migrations(active_engine: Engine) -> None:
    """Safely add Phase 2 nullable columns to existing SQLite tables without dropping data."""
    if not str(active_engine.url).startswith("sqlite"):
        return

    inspector = inspect(active_engine)
    existing_tables = set(inspector.get_table_names())

    with active_engine.begin() as conn:
        for table_name, columns in _SAFE_ADDITIVE_COLUMNS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_type in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"))


def init_db(target_engine: Engine | None = None) -> None:
    """Create all database tables and apply safe additive column migrations."""
    active_engine = target_engine or default_engine
    Base.metadata.create_all(bind=active_engine)
    _apply_safe_sqlite_migrations(active_engine)


if __name__ == "__main__":
    init_db()
    print("AeroResQ SQLite database initialized successfully.")
