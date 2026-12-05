"""FastAPI application entrypoint for AeroResQ backend."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes.frames import router as frames_router
from app.api.routes.health import router as health_router
from app.api.routes.media import router as media_router
from app.api.routes.missions import router as missions_router
from app.api.routes.telemetry import router as telemetry_router
from app.core.config import get_settings
from app.db.init_db import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema on application startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="AeroResQ Phase 2 Backend API (Media Management, Frame Extraction, EXIF & Telemetry)",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_error(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        """Return a sanitized 500 error without exposing internal DB details."""
        logger.exception("Database operation failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "A database error occurred while processing the request."},
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        """Catch-all handler to prevent leaking stack traces or filesystem paths."""
        logger.exception("Unexpected server error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected internal server error occurred."},
        )

    application.include_router(health_router, prefix=settings.api_prefix)
    application.include_router(missions_router, prefix=settings.api_prefix)
    application.include_router(media_router, prefix=settings.api_prefix)
    application.include_router(frames_router, prefix=settings.api_prefix)
    application.include_router(telemetry_router, prefix=settings.api_prefix)
    return application


app = create_app()
