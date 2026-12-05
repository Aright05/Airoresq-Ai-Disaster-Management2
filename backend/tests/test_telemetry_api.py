"""Integration tests for telemetry upload, location retrieval, upload order, and size limits."""

from pathlib import Path

import cv2
from fastapi.testclient import TestClient
import numpy as np

from app.core.config import get_settings


def _create_video_bytes(tmp_path: Path, frame_count: int = 20, fps: float = 5.0) -> bytes:
    video_path = tmp_path / "tel_vid.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, fps, (64, 48))
    for i in range(frame_count):
        frame = np.full((48, 64, 3), fill_value=(i * 10) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return video_path.read_bytes()


def _sample_csv_telemetry() -> bytes:
    return (
        "timestamp_seconds,latitude,longitude,altitude_meters\n"
        "0.0,13.0800,80.2700,40.0\n"
        "2.0,13.0820,80.2720,42.0\n"
    ).encode("utf-8")


def test_workflow_a_telemetry_before_frame_extraction(client: TestClient, tmp_path: Path) -> None:
    """Workflow A: upload video -> upload telemetry -> extract frames -> verify locations."""
    mission_id = client.post("/api/v1/missions", json={"name": "WF-A", "disaster_type": "flood"}).json()["id"]
    vid_bytes = _create_video_bytes(tmp_path)
    media_id = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("clip.mp4", vid_bytes, "video/mp4")},
    ).json()["id"]

    # Telemetry uploaded before frames exist
    tel_resp = client.post(
        f"/api/v1/media/{media_id}/telemetry",
        files={"file": ("flight.csv", _sample_csv_telemetry(), "text/csv")},
    )
    assert tel_resp.status_code == 200
    assert tel_resp.json()["valid_count"] == 2
    assert tel_resp.json()["associated_locations_count"] == 0

    # Extract frames at 1.0s interval (frames at 0s, 1s, 2s, 3s)
    ext_resp = client.post(
        f"/api/v1/media/{media_id}/extract-frames",
        json={"interval_seconds": 1.0, "extractor": "opencv"},
    )
    assert ext_resp.status_code == 200
    assert ext_resp.json()["extracted_frame_count"] == 4

    # Verify locations were automatically associated!
    loc_resp = client.get(f"/api/v1/media/{media_id}/locations")
    assert loc_resp.status_code == 200
    locs = loc_resp.json()
    assert len(locs) == 4
    assert locs[0]["precision_level"] == "EXACT_FRAME_GPS"
    assert locs[1]["precision_level"] == "INTERPOLATED_TELEMETRY"
    assert locs[2]["precision_level"] == "EXACT_FRAME_GPS"
    assert locs[3]["precision_level"] == "UNAVAILABLE"
    assert locs[3]["latitude"] is None and locs[3]["longitude"] is None


def test_workflow_b_extract_then_telemetry_and_idempotency(client: TestClient, tmp_path: Path) -> None:
    """Workflow B: extract frames -> upload telemetry -> re-upload does not duplicate rows."""
    mission_id = client.post("/api/v1/missions", json={"name": "WF-B", "disaster_type": "fire"}).json()["id"]
    vid_bytes = _create_video_bytes(tmp_path)
    media_id = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("clip.mp4", vid_bytes, "video/mp4")},
    ).json()["id"]

    client.post(f"/api/v1/media/{media_id}/extract-frames", json={"interval_seconds": 1.0, "extractor": "opencv"})

    r1 = client.post(
        f"/api/v1/media/{media_id}/telemetry",
        files={"file": ("flight.csv", _sample_csv_telemetry(), "text/csv")},
    )
    assert r1.status_code == 200
    assert r1.json()["associated_locations_count"] == 4

    # Re-upload telemetry: must replace rather than duplicate
    r2 = client.post(
        f"/api/v1/media/{media_id}/telemetry",
        files={"file": ("flight.csv", _sample_csv_telemetry(), "text/csv")},
    )
    assert r2.status_code == 200
    locs = client.get(f"/api/v1/media/{media_id}/locations").json()
    assert len(locs) == 4


def test_telemetry_endpoint_errors_and_isolation(client: TestClient, tmp_path: Path) -> None:
    """Verify 404 for missing media, 415 for bad extension, and per-media location isolation."""
    assert client.get("/api/v1/media/missing-id/locations").status_code == 404
    assert (
        client.post(
            "/api/v1/media/missing-id/telemetry",
            files={"file": ("a.csv", _sample_csv_telemetry(), "text/csv")},
        ).status_code
        == 404
    )

    mission_id = client.post("/api/v1/missions", json={"name": "Iso", "disaster_type": "other"}).json()["id"]
    vid_bytes = _create_video_bytes(tmp_path)
    m1 = client.post(f"/api/v1/missions/{mission_id}/media", files={"file": ("v1.mp4", vid_bytes, "video/mp4")}).json()["id"]
    m2 = client.post(f"/api/v1/missions/{mission_id}/media", files={"file": ("v2.mp4", vid_bytes, "video/mp4")}).json()["id"]

    bad_ext = client.post(
        f"/api/v1/media/{m1}/telemetry",
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 415

    client.post(f"/api/v1/media/{m1}/extract-frames", json={"interval_seconds": 2.0, "extractor": "opencv"})
    client.post(f"/api/v1/media/{m1}/telemetry", files={"file": ("f.csv", _sample_csv_telemetry(), "text/csv")})

    assert len(client.get(f"/api/v1/media/{m1}/locations").json()) > 0
    assert client.get(f"/api/v1/media/{m2}/locations").json() == []


def test_telemetry_upload_size_limit_and_cleanup(
    client: TestClient,
    tmp_path: Path,
    isolated_storage: Path,
    monkeypatch,
) -> None:
    """Verify telemetry upload enforces max_upload_size_bytes and cleans up oversized files."""
    mission_id = client.post("/api/v1/missions", json={"name": "SizeTel", "disaster_type": "other"}).json()["id"]
    vid_bytes = _create_video_bytes(tmp_path)
    media_id = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("v.mp4", vid_bytes, "video/mp4")},
    ).json()["id"]

    payload = _sample_csv_telemetry()
    exact_len = len(payload)

    # Below limit
    monkeypatch.setenv("AERORESQ_MAX_UPLOAD_SIZE_BYTES", str(exact_len + 100))
    get_settings.cache_clear()
    assert (
        client.post(
            f"/api/v1/media/{media_id}/telemetry",
            files={"file": ("ok.csv", payload, "text/csv")},
        ).status_code
        == 200
    )

    # Exactly at limit
    monkeypatch.setenv("AERORESQ_MAX_UPLOAD_SIZE_BYTES", str(exact_len))
    get_settings.cache_clear()
    assert (
        client.post(
            f"/api/v1/media/{media_id}/telemetry",
            files={"file": ("exact.csv", payload, "text/csv")},
        ).status_code
        == 200
    )

    # Exceeding limit -> 413 and no .tmp leftover
    monkeypatch.setenv("AERORESQ_MAX_UPLOAD_SIZE_BYTES", str(exact_len - 1))
    get_settings.cache_clear()
    oversized = client.post(
        f"/api/v1/media/{media_id}/telemetry",
        files={"file": ("big.csv", payload, "text/csv")},
    )
    assert oversized.status_code == 413
    media_dir = isolated_storage / "missions" / mission_id / media_id
    assert list(media_dir.glob("*.tmp")) == []
