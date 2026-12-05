"""Custom exceptions for AeroResQ AI inference pipelines."""


class AIPipelineError(Exception):
    """Base exception for AI pipeline errors."""


class ModelNotLoadedError(AIPipelineError):
    """Raised when inference is attempted before a model is loaded."""


class DeviceUnavailableError(AIPipelineError):
    """Raised when a requested compute device (e.g. CUDA) is unavailable and fallback is disabled."""


class CudaOutOfMemoryError(AIPipelineError):
    """Raised when GPU inference or model loading exhausts available VRAM."""


class InvalidInferenceRequestError(AIPipelineError):
    """Raised when an inference request violates pipeline or domain constraints."""
