"""AeroResQ AI pipelines foundation package (no models loaded on import)."""

from ai_pipelines.base import BaseInferencePipeline
from ai_pipelines.configs import InferenceConfig
from ai_pipelines.contracts import (
    BoundingBox,
    DamageSeverity,
    DetectionResult,
    InferenceRequest,
    InferenceResponse,
    PipelineType,
    VerificationStatus,
)
from ai_pipelines.device import DeviceDiagnostics, get_device_diagnostics, release_cuda_memory, select_device
from ai_pipelines.exceptions import (
    AIPipelineError,
    CudaOutOfMemoryError,
    DeviceUnavailableError,
    InvalidInferenceRequestError,
    ModelNotLoadedError,
)

__all__ = [
    "AIPipelineError",
    "BaseInferencePipeline",
    "BoundingBox",
    "CudaOutOfMemoryError",
    "DamageSeverity",
    "DetectionResult",
    "DeviceDiagnostics",
    "DeviceUnavailableError",
    "InferenceConfig",
    "InferenceRequest",
    "InferenceResponse",
    "InvalidInferenceRequestError",
    "ModelNotLoadedError",
    "PipelineType",
    "VerificationStatus",
    "get_device_diagnostics",
    "release_cuda_memory",
    "select_device",
]
