"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from backend.schemas import HealthResponse
from backend.services.detection_service import get_health_status

router = APIRouter(prefix="/api", tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check backend health and AI model status",
    description="Returns application status, Python version, singleton YOLO11n model status, CUDA availability, and GPU device name.",
)
def health_check() -> HealthResponse:
    """Return service and GPU model readiness."""
    return get_health_status()
