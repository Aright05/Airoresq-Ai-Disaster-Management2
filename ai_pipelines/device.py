"""Safe runtime device selection and diagnostics (no GPU allocation on import)."""

import gc
import importlib
from typing import Any, List, Optional

from pydantic import BaseModel, Field

from ai_pipelines.contracts import DeviceRequest
from ai_pipelines.exceptions import DeviceUnavailableError


class DeviceDiagnostics(BaseModel):
    """Runtime hardware and PyTorch device diagnostics."""

    pytorch_available: bool
    pytorch_version: Optional[str] = None
    cuda_available: bool = False
    cuda_device_count: int = 0
    cuda_device_name: Optional[str] = None
    total_vram_mb: Optional[float] = None
    allocated_vram_mb: Optional[float] = None
    selected_device: str = "cpu"
    fallback_occurred: bool = False
    warnings: List[str] = Field(default_factory=list)


def _import_torch() -> Optional[Any]:
    """Lazily import torch without failing if absent."""
    try:
        return importlib.import_module("torch")
    except ImportError:
        return None


def get_device_diagnostics(
    selected_device: str = "cpu",
    fallback_occurred: bool = False,
    warnings: Optional[List[str]] = None,
) -> DeviceDiagnostics:
    """Inspect PyTorch and CUDA availability without allocating tensors."""
    torch_mod = _import_torch()
    warn_list = list(warnings or [])

    if torch_mod is None:
        return DeviceDiagnostics(
            pytorch_available=False,
            selected_device="cpu",
            fallback_occurred=fallback_occurred,
            warnings=warn_list + ["PyTorch is not installed in the active environment."],
        )

    pytorch_version = getattr(torch_mod, "__version__", None)
    cuda_mod = getattr(torch_mod, "cuda", None)
    cuda_available = bool(
        cuda_mod and callable(getattr(cuda_mod, "is_available", None)) and cuda_mod.is_available()
    )

    device_count = 0
    device_name: Optional[str] = None
    total_vram_mb: Optional[float] = None
    allocated_vram_mb: Optional[float] = None

    if cuda_available:
        try:
            device_count = int(cuda_mod.device_count())
            if device_count > 0:
                device_name = str(cuda_mod.get_device_name(0))
                props = cuda_mod.get_device_properties(0)
                total_vram_mb = round(props.total_memory / (1024 * 1024), 2)
                allocated_vram_mb = round(cuda_mod.memory_allocated(0) / (1024 * 1024), 2)
        except Exception as exc:  # pragma: no cover - defensive hardware query
            warn_list.append(f"CUDA property query warning: {type(exc).__name__}")

    return DeviceDiagnostics(
        pytorch_available=True,
        pytorch_version=pytorch_version,
        cuda_available=cuda_available,
        cuda_device_count=device_count,
        cuda_device_name=device_name,
        total_vram_mb=total_vram_mb,
        allocated_vram_mb=allocated_vram_mb,
        selected_device=selected_device,
        fallback_occurred=fallback_occurred,
        warnings=warn_list,
    )


def select_device(
    requested_device: DeviceRequest = "auto",
    allow_cpu_fallback: bool = True,
) -> DeviceDiagnostics:
    """Resolve requested compute device safely with explicit CPU fallback diagnostics."""
    req = requested_device.lower().strip()
    diag = get_device_diagnostics(selected_device="cpu")

    if req == "cpu":
        return diag.model_copy(update={"selected_device": "cpu", "fallback_occurred": False})

    if req == "auto":
        if diag.cuda_available:
            return diag.model_copy(update={"selected_device": "cuda:0", "fallback_occurred": False})
        warnings = list(diag.warnings) + ["CUDA unavailable; using CPU device."]
        return diag.model_copy(
            update={"selected_device": "cpu", "fallback_occurred": False, "warnings": warnings}
        )

    if req in {"cuda", "cuda:0"}:
        if diag.cuda_available:
            return diag.model_copy(update={"selected_device": "cuda:0", "fallback_occurred": False})
        if allow_cpu_fallback:
            warnings = list(diag.warnings) + [
                "Requested CUDA device is unavailable; explicitly falling back to CPU."
            ]
            return diag.model_copy(
                update={"selected_device": "cpu", "fallback_occurred": True, "warnings": warnings}
            )
        raise DeviceUnavailableError(
            "Requested CUDA device is unavailable and CPU fallback is disabled."
        )

    raise DeviceUnavailableError(f"Unsupported requested_device: {requested_device}")


def release_cuda_memory() -> None:
    """Run garbage collection and clear PyTorch CUDA cache if available."""
    gc.collect()
    torch_mod = _import_torch()
    if torch_mod is not None:
        cuda_mod = getattr(torch_mod, "cuda", None)
        if cuda_mod and callable(getattr(cuda_mod, "is_available", None)) and cuda_mod.is_available():
            cuda_mod.empty_cache()
