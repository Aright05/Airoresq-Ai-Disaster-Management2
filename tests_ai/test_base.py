"""Tests for BaseInferencePipeline abstract interface and lifecycle enforcement."""

import pytest

from ai_pipelines.base import BaseInferencePipeline
from ai_pipelines.contracts import InferenceRequest, InferenceResponse, PipelineType
from ai_pipelines.device import DeviceDiagnostics, select_device
from ai_pipelines.exceptions import ModelNotLoadedError


def test_abstract_interface_cannot_be_instantiated_directly() -> None:
    """Verify BaseInferencePipeline enforces abstract methods."""
    with pytest.raises(TypeError):
        BaseInferencePipeline()  # type: ignore[abstract]

    class IncompletePipeline(BaseInferencePipeline):
        @property
        def pipeline_type(self) -> PipelineType:
            return "human_detection"

    with pytest.raises(TypeError):
        IncompletePipeline()  # type: ignore[abstract]


def test_concrete_pipeline_lifecycle_and_context_manager() -> None:
    """Verify load -> predict -> unload lifecycle and context manager cleanup."""

    class DummyPipeline(BaseInferencePipeline):
        def __init__(self) -> None:
            self._loaded = False
            self._diag = select_device("cpu")

        @property
        def pipeline_type(self) -> PipelineType:
            return "human_detection"

        @property
        def is_ready(self) -> bool:
            return self._loaded

        def load_model(self) -> None:
            self._loaded = True

        def unload_model(self) -> None:
            self._loaded = False

        def predict(self, request: InferenceRequest) -> InferenceResponse:
            if not self._loaded:
                raise ModelNotLoadedError("Model must be loaded before inference.")
            return InferenceResponse(
                media_id=request.media_id,
                pipeline_type=self.pipeline_type,
                model_name="dummy",
                model_version="0.0.1",
                device_used=self._diag.selected_device,
                processing_time_ms=1.0,
                detections=[],
            )

        def get_device_info(self) -> DeviceDiagnostics:
            return self._diag

        def get_model_metadata(self) -> dict:
            return {"model_name": "dummy", "model_version": "0.0.1"}

    pipe = DummyPipeline()
    req = InferenceRequest(
        media_id="m1",
        image_path="frame.jpg",
        pipeline_type="human_detection",
    )

    assert pipe.is_ready is False
    with pytest.raises(ModelNotLoadedError):
        pipe.predict(req)

    with pipe as active_pipe:
        assert active_pipe.is_ready is True
        resp = active_pipe.predict(req)
        assert resp.success is True
        assert resp.device_used == "cpu"

    assert pipe.is_ready is False
