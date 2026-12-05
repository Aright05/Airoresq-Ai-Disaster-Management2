"""Tests for video frame extraction and frame retrieval APIs."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
from fastapi.testclient import TestClient
import numpy as np

from app.services.frame_extraction_service import _MEDIA_LOCKS
from app.utils.file_storage import resolve_storage_path


def _create_test_video(tmp_path: Path, frame_count: int = 20, fps: float = 5.0) -> bytes:
    """Generate a temporary 4-second MP4 video (20 frames at 5 FPS)."""
    video_path = tmp_path / "test_vid.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, fps, (64, 48))
    for i in range(frame_count):
        frame = np.full((48, 64, 3), fill_value=(i * 12) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return video_path.read_bytes()


def _upload_sample_video(client: TestClient, tmp_path: Path) -> str:
    mission_id = client.post("/api/v1/missions", json={"name": "Frame Mission", "disaster_type": "earthquake"}).json()["id"]
    mp4_bytes = _create_test_video(tmp_path)
    resp = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("survey.mp4", mp4_bytes, "video/mp4")},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_valid_video_extraction_and_numbering(client: TestClient, tmp_path: Path) -> None:
    """Verify extraction produces zero-indexed frames, configurable interval, and retrieval."""
    media_id = _upload_sample_video(client, tmp_path)

    resp = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 1.0, "extractor": "opencv"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["media_id"] == media_id
    assert data["interval_seconds"] == 1.0
    assert data["extracted_frame_count"] == 4
    assert [f["frame_index"] for f in data["frames"]] == [0, 1, 2, 3]
    assert data["frames"][0]["timestamp_seconds"] == 0.0

    # List frames endpoint
    list_resp = client.get(f"/api/v1/media/{media_id}/frames")
    assert list_resp.status_code == 200
    assert list_resp.json()["extracted_frame_count"] == 4

    # Retrieve frame 0 and frame 2
    img_resp = client.get(f"/api/v1/media/{media_id}/frames/0")
    assert img_resp.status_code == 200
    assert img_resp.headers["content-type"].startswith("image/jpeg")
    assert len(img_resp.content) > 0

    # Missing frame index -> 404
    missing_frame = client.get(f"/api/v1/media/{media_id}/frames/99")
    assert missing_frame.status_code == 404

    # Silent overwrite blocked -> 409
    dup_resp = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 1.0, "extractor": "opencv"},
    )
    assert dup_resp.status_code == 409


def test_invalid_interval_and_missing_media(client: TestClient, tmp_path: Path) -> None:
    """Verify <=0 intervals return 422 and missing media returns 404."""
    media_id = _upload_sample_video(client, tmp_path)

    bad_interval = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 0},
    )
    assert bad_interval.status_code == 422

    neg_interval = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": -2.0},
    )
    assert neg_interval.status_code == 422

    missing_media = client.post(
        "/api/v1/media/non-existent/extract-frames",
        json={"interval_seconds": 2.0},
    )
    assert missing_media.status_code == 404


def test_missing_ffmpeg_error_handled_clearly(client: TestClient, tmp_path: Path, monkeypatch) -> None:
    """Verify requesting extractor='ffmpeg' when FFmpeg is absent returns 503."""
    media_id = _upload_sample_video(client, tmp_path)
    monkeypatch.setattr("app.services.frame_extraction_service.is_ffmpeg_available", lambda: False)

    resp = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 2.0, "extractor": "ffmpeg"},
    )
    assert resp.status_code == 503
    assert "FFmpeg" in resp.json()["detail"]


def test_corrupt_video_extraction_returns_400(client: TestClient, tmp_path: Path) -> None:
    """Verify corrupted video file fails cleanly during extraction."""
    media_id = _upload_sample_video(client, tmp_path)
    # Corrupt the stored video file on disk after upload to test extraction error handling
    mission_list = client.get("/api/v1/missions").json()
    media_list = client.get(f"/api/v1/missions/{mission_list[0]['id']}/media").json()
    stored_path = resolve_storage_path(media_list[0]["storage_key"])
    stored_path.write_bytes(b"\x00\x00\x00\x18ftypcorrupted_bytes")

    resp = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 1.0, "extractor": "opencv"},
    )
    assert resp.status_code == 400


def test_concurrent_frame_extraction_same_media_guarded(client: TestClient, tmp_path: Path) -> None:
    """Verify concurrent extraction requests for the same media do not corrupt manifest."""
    media_id = _upload_sample_video(client, tmp_path)

    def _call_extract() -> int:
        r = client.post(
            f"/api/v1/media/{media_id}/extract-frames",
            json={"interval_seconds": 1.0, "extractor": "opencv", "overwrite": False},
        )
        return r.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_call_extract)
        f2 = pool.submit(_call_extract)
        statuses = sorted([f1.result(), f2.result()])

    assert statuses == [200, 409]
    assert media_id not in _MEDIA_LOCKS
    frames_resp = client.get(f"/api/v1/media/{media_id}/frames")
    assert frames_resp.status_code == 200
    assert frames_resp.json()["extracted_frame_count"] == 4

