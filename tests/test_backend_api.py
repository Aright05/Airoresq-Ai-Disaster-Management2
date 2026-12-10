"""Automated API tests for the AeroResQ AI FastAPI backend (Phase 2)."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import cv2
import pytest
import torch
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings  # noqa: E402
from backend.main import app  # noqa: E402
from backend.services import detection_service  # noqa: E402

BUS_IMAGE_PATH = (
    PROJECT_ROOT / ".venv" / "Lib" / "site-packages" / "ultralytics" / "assets" / "bus.jpg"
)


@pytest.fixture(scope="module")
def api_client() -> TestClient:
    """Create a module-scoped TestClient so YOLO11n initializes once."""
    with TestClient(app) as client:
        yield client


def test_health_endpoint(api_client: TestClient) -> None:
    """Verify /api/health returns runtime, CUDA, and loaded model status."""
    resp = api_client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["model_status"] == "loaded"
    assert data["model_name"] == "yolo11n.pt"
    assert data["cuda_available"] is torch.cuda.is_available()
    if torch.cuda.is_available():
        assert data["device"].startswith("cuda")
        assert data["gpu_name"]


def test_valid_image_upload_and_outputs(api_client: TestClient) -> None:
    """Verify /api/detect/image processes a real image and serves annotated outputs."""
    assert BUS_IMAGE_PATH.exists()
    with BUS_IMAGE_PATH.open("rb") as fh:
        resp = api_client.post(
            "/api/detect/image",
            files={"file": ("bus.jpg", fh, "image/jpeg")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["filename"] == "bus.jpg"
    assert data["total_humans"] == 4
    assert len(data["detections"]) == 4
    assert data["processing_time_seconds"] >= 0.0
    for det in data["detections"]:
        assert det["class_name"] == "person"
        assert 0.0 < det["confidence"] <= 1.0
        x1, y1, x2, y2 = det["bbox_xyxy"]
        assert x2 > x1 and y2 > y1

    img_resp = api_client.get(data["annotated_image_url"])
    assert img_resp.status_code == 200
    assert img_resp.headers["content-type"] == "image/jpeg"
    assert len(img_resp.content) > 0

    dl_resp = api_client.get(f"{data['annotated_image_url']}?download=true")
    assert dl_resp.status_code == 200
    assert "attachment" in dl_resp.headers.get("content-disposition", "")

    meta_resp = api_client.get(data["metadata_url"])
    assert meta_resp.status_code == 200
    meta = meta_resp.json()
    assert meta["source_image"] == "bus.jpg"
    assert ":\\" not in meta["model_path"]  # No internal server path exposure


def test_invalid_image_upload(api_client: TestClient) -> None:
    """Verify unsupported extension and corrupt image bytes are rejected with 400."""
    resp_ext = api_client.post(
        "/api/detect/image",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp_ext.status_code == 400

    resp_corrupt = api_client.post(
        "/api/detect/image",
        files={"file": ("bad.jpg", b"not-a-valid-jpeg", "image/jpeg")},
    )
    assert resp_corrupt.status_code == 400


def test_valid_video_upload_and_outputs(
    api_client: TestClient, tmp_path: Path
) -> None:
    """Verify /api/detect/video processes a short MP4 and serves annotated video."""
    img = cv2.imread(str(BUS_IMAGE_PATH))
    assert img is not None
    h, w = img.shape[:2]
    vid_path = tmp_path / "mini.mp4"
    writer = cv2.VideoWriter(
        str(vid_path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (w, h)
    )
    assert writer.isOpened()
    for _ in range(4):
        writer.write(img)
    writer.release()

    with vid_path.open("rb") as fh:
        resp = api_client.post(
            "/api/detect/video",
            files={"file": ("mini.mp4", fh, "video/mp4")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["filename"] == "mini.mp4"
    assert data["total_frames"] == 4
    assert data["total_detections"] == 16
    assert data["max_humans_per_frame"] == 4
    assert data["average_humans_per_frame"] == 4.0
    assert len(data["frame_results"]) == 4
    assert data["frame_results"][0]["timestamp_seconds"] == 0.0
    assert data["frame_results"][1]["timestamp_seconds"] == 0.1

    vid_resp = api_client.get(data["annotated_video_url"])
    assert vid_resp.status_code == 200
    assert vid_resp.headers["content-type"] == "video/mp4"
    assert len(vid_resp.content) > 0


def test_invalid_video_upload(api_client: TestClient) -> None:
    """Verify unsupported extension and corrupt video bytes are rejected with 400."""
    resp_ext = api_client.post(
        "/api/detect/video",
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert resp_ext.status_code == 400

    resp_corrupt = api_client.post(
        "/api/detect/video",
        files={"file": ("bad.mp4", b"not-a-valid-mp4", "video/mp4")},
    )
    assert resp_corrupt.status_code == 400


def test_invalid_output_identifier(api_client: TestClient) -> None:
    """Verify invalid IDs, traversal attempts, and missing outputs are rejected."""
    assert api_client.get("/api/outputs/bad..file.jpg").status_code == 400
    assert api_client.get("/api/outputs/secret.py").status_code == 400
    assert api_client.get("/api/outputs/nonexistent123_annotated.jpg").status_code == 404


def test_oversized_upload_rejection(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify uploads exceeding max_image_size_bytes return HTTP 413."""
    small_settings = dataclasses.replace(settings, max_image_size_bytes=512)
    monkeypatch.setattr(detection_service, "settings", small_settings)

    payload = b"x" * 1024
    resp = api_client.post(
        "/api/detect/image",
        files={"file": ("large.jpg", payload, "image/jpeg")},
    )
    assert resp.status_code == 413


def test_cors_configuration(api_client: TestClient) -> None:
    """Verify CORS allows local frontend origin and rejects unknown origins."""
    allowed = api_client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = api_client.options(
        "/api/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in blocked.headers


def test_swagger_docs_available(api_client: TestClient) -> None:
    """Verify /docs and /redoc endpoints are configured and reachable."""
    assert api_client.get("/docs").status_code == 200
    assert api_client.get("/redoc").status_code == 200


def test_valid_frame_detection_without_disk_writes(api_client: TestClient) -> None:
    """Verify /api/detect/frame returns detections in memory with zero disk output."""
    assert BUS_IMAGE_PATH.exists()
    outputs_before = set(settings.output_dir.glob("*")) if settings.output_dir.exists() else set()
    uploads_before = set(settings.upload_dir.glob("*")) if settings.upload_dir.exists() else set()

    with BUS_IMAGE_PATH.open("rb") as fh:
        resp = api_client.post(
            "/api/detect/frame",
            files={"file": ("frame.jpg", fh, "image/jpeg")},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["frame_width"] == 810
    assert data["frame_height"] == 1080
    assert data["human_count"] == 4
    assert len(data["detections"]) == 4
    assert data["inference_time_ms"] >= 0.0
    for det in data["detections"]:
        assert det["class_name"] == "person"
        assert 0.0 < det["confidence"] <= 1.0
        x1, y1, x2, y2 = det["bbox_xyxy"]
        assert x2 > x1 and y2 > y1

    outputs_after = set(settings.output_dir.glob("*")) if settings.output_dir.exists() else set()
    uploads_after = set(settings.upload_dir.glob("*")) if settings.upload_dir.exists() else set()
    assert outputs_after == outputs_before
    assert uploads_after == uploads_before


def test_invalid_and_empty_frame_uploads(api_client: TestClient) -> None:
    """Verify invalid JPEG bytes, empty upload, and wrong format return HTTP 400."""
    resp_empty = api_client.post(
        "/api/detect/frame",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert resp_empty.status_code == 400

    resp_corrupt = api_client.post(
        "/api/detect/frame",
        files={"file": ("corrupt.jpg", b"not-a-jpeg", "image/jpeg")},
    )
    assert resp_corrupt.status_code == 400

    resp_ext = api_client.post(
        "/api/detect/frame",
        files={"file": ("frame.png", b"png-bytes", "image/png")},
    )
    assert resp_ext.status_code == 400


def test_oversized_frame_rejection(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify frames exceeding max_frame_size_bytes return HTTP 413."""
    small_settings = dataclasses.replace(settings, max_frame_size_bytes=256)
    monkeypatch.setattr(detection_service, "settings", small_settings)

    resp = api_client.post(
        "/api/detect/frame",
        files={"file": ("large.jpg", b"x" * 512, "image/jpeg")},
    )
    assert resp.status_code == 413
