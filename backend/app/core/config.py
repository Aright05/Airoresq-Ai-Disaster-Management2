"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


class Settings(BaseSettings):
    """Runtime configuration for the AeroResQ backend."""

    model_config = SettingsConfigDict(
        env_prefix="AERORESQ_",
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AeroResQ Backend"
    env: str = "development"
    api_prefix: str = "/api/v1"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'aeroresq.db').as_posix()}"
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    device: str = "cpu"

    # Phase 2 media & telemetry settings
    storage_dir: str = (BACKEND_DIR / "storage").as_posix()
    max_upload_size_bytes: int = 500 * 1024 * 1024  # 500 MB default
    default_frame_interval_seconds: float = 2.0
    max_interpolation_gap_seconds: float = 10.0

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> List[str]:
        """Support comma-separated CORS origins in environment variables."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        raise ValueError("Invalid AERORESQ_CORS_ORIGINS configuration.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
