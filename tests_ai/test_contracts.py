"""Tests for InferenceRequest, DetectionResult, InferenceResponse, and InferenceConfig."""

import pytest
from pydantic import ValidationError

from ai_pipelines.configs import InferenceConfig
from ai_pipelines.contracts import BoundingBox, DetectionResult, InferenceRequest, InferenceResponse


def test_valid_inference_request_and_response() -> None:
    """Verify valid request, detection, and response contracts serialize cleanly."""
    req = InferenceRequest(
        media_id="med-1",
        image_path="storage/missions/m1/med-1/frames/frame_000000.jpg",
        pipeline_type="human_detection",
        confidence_threshold=0.35,
        requested_device="auto",
        frame_index=0,
        timestamp_seconds=0.0,
    )
    det = DetectionResult(
        label="potential_human",
        confidence=0.82,
        bbox=BoundingBox(x1=10.0, y1=20.0, x2=50.0, y2=80.0),
    )
    resp = InferenceResponse(
        media_id=req.media_id,
        pipeline_type=req.pipeline_type,
        model_name="placeholder",
        model_version="0.0.0",
        device_used="cpu",
        processing_time_ms=12.5,
        detections=[det],
    )
    assert resp.success is True
    assert resp.detections[0].verification_status == "unreviewed"
    assert resp.detections[0].severity_supported is False
    assert resp.detections[0].damage_severity == "unclassified"
    assert resp.detections[0].latitude is None
    assert resp.detections[0].longitude is None


def test_invalid_confidence_values_rejected() -> None:
    """Verify confidence < 0 or > 1 fails validation in requests and detections."""
    with pytest.raises(ValidationError):
        InferenceRequest(
            media_id="med-1",
            image_path="frame.jpg",
            pipeline_type="human_detection",
            confidence_threshold=1.5,
        )

    with pytest.raises(ValidationError):
        DetectionResult(label="potential_human", confidence=-0.1)

    with pytest.raises(ValidationError):
        DetectionResult(label="potential_human", confidence=1.01)


def test_invalid_bounding_boxes_rejected() -> None:
    """Verify negative coordinates and inverted x2 < x1 / y2 < y1 fail validation."""
    with pytest.raises(ValidationError):
        BoundingBox(x1=-1.0, y1=0.0, x2=10.0, y2=10.0)

    with pytest.raises(ValidationError):
        BoundingBox(x1=50.0, y1=10.0, x2=20.0, y2=30.0)

    with pytest.raises(ValidationError):
        BoundingBox(x1=10.0, y1=40.0, x2=20.0, y2=30.0)


def test_safe_default_severity_and_human_verification_rules() -> None:
    """Verify severity cannot be claimed when severity_supported=False and GPS must be paired."""
    with pytest.raises(ValidationError):
        DetectionResult(
            label="building",
            confidence=0.7,
            severity_supported=False,
            damage_severity="major_damage",
        )

    ok_damage = DetectionResult(
        label="building",
        confidence=0.7,
        severity_supported=True,
        damage_severity="major_damage",
    )
    assert ok_damage.damage_severity == "major_damage"

    with pytest.raises(ValidationError):
        DetectionResult(label="potential_human", confidence=0.5, latitude=13.0, longitude=None)


def test_inference_config_safe_defaults() -> None:
    """Verify InferenceConfig defaults match Phase 3.1 hardware and safety rules."""
    cfg = InferenceConfig()
    assert cfg.default_device == "auto"
    assert cfg.fallback_device == "cpu"
    assert cfg.image_size == 640
    assert cfg.batch_size == 1
    assert cfg.default_confidence_threshold == 0.25
    assert cfg.human_verification_required is True
    assert cfg.damage_severity_supported is False
