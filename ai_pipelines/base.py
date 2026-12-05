"""Abstract base interface for independent AeroResQ AI pipelines."""

from abc import ABC, abstractmethod
from typing import Any, Dict

from ai_pipelines.contracts import InferenceRequest, InferenceResponse, PipelineType
from ai_pipelines.device import DeviceDiagnostics


class BaseInferencePipeline(ABC):
    """Shared inference contract with independent model lifecycle per pipeline."""

    @property
    @abstractmethod
    def pipeline_type(self) -> PipelineType:
        """Return the pipeline identifier ('human_detection' or 'damage_detection')."""

    @property
    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if the model is loaded and ready for inference."""

    @abstractmethod
    def load_model(self) -> None:
        """Load model weights onto the configured device."""

    @abstractmethod
    def unload_model(self) -> None:
        """Release model weights and clear device memory."""

    @abstractmethod
    def predict(self, request: InferenceRequest) -> InferenceResponse:
        """Run inference on a single image or extracted frame."""

    @abstractmethod
    def get_device_info(self) -> DeviceDiagnostics:
        """Return current compute device diagnostics."""

    @abstractmethod
    def get_model_metadata(self) -> Dict[str, Any]:
        """Return model name, version, license, and capability metadata."""

    def __enter__(self) -> "BaseInferencePipeline":
        """Load model when entering a sequential inference context."""
        self.load_model()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Always unload model and release memory on context exit."""
        self.unload_model()
