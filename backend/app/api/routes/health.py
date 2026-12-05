"""Hardware-aware health check endpoint."""

import importlib
import platform
import shutil
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    service: str
    python_version: str
    pytorch_version: Optional[str]
    cuda_available: bool
    active_device: str
    ffmpeg_available: bool


def _probe_pytorch() -> tuple[Optional[str], bool]:
    """Safely inspect PyTorch and CUDA availability without requiring torch."""
    try:
        torch_mod = importlib.import_module("torch")
    except ImportError:
        return None, False

    pytorch_version = getattr(torch_mod, "__version__", None)
    cuda_mod = getattr(torch_mod, "cuda", None)
    cuda_available = bool(cuda_mod and callable(getattr(cuda_mod, "is_available", None)) and cuda_mod.is_available())
    return pytorch_version, cuda_available


@router.get("/health", response_model=HealthResponse, summary="Check backend and hardware readiness")
def get_health() -> HealthResponse:
    """Return service status, Python version, optional PyTorch/CUDA state, and FFmpeg availability."""
    settings = get_settings()
    pytorch_version, cuda_available = _probe_pytorch()
    requested_device = settings.device.lower().strip()

    if cuda_available and requested_device in {"auto", "cuda", "cuda:0"}:
        active_device = "cuda:0"
    else:
        active_device = "cpu"

    return HealthResponse(
        status="ok",
        service="aeroresq-backend",
        python_version=platform.python_version(),
        pytorch_version=pytorch_version,
        cuda_available=cuda_available,
        active_device=active_device,
        ffmpeg_available=shutil.which("ffmpeg") is not None,
    )
