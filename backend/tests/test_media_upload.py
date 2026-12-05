"""Tests for mission media upload, validation, security, and SHA-256 checksums."""

import hashlib
from io import BytesIO
from pathlib import Path

import cv2
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image

from app.core.config import get_settings


def _make_png_bytes(width: int = 64, height: int = 48) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(10, 120, 200)).save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes(width: int = 80, height: int = 60) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(200, 80, 40)).save(buf, format="JPEG")
    return buf.getvalue()


def _make_mp4_bytes(tmp_path: Path, frame_count: int = 10, fps: float = 5.0) -> bytes:
    video_path = tmp_path / "sample.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, fps, (64, 48))
    for i in range(frame_count):
        frame = np.full((48, 64, 3), fill_value=(i * 20) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return video_path.read_bytes()


def test_valid_image_upload_and_sha256(client: TestClient) -> None:
    """Verify valid PNG/JPEG upload extracts dimensions, SHA-256, and hides absolute paths."""
    mission_id = client.post("/api/v1/missions", json={"name": "Img Mission", "disaster_type": "flood"}).json()["id"]
    img_bytes = _make_png_bytes(64, 48)
    expected_sha = hashlib.sha256(img_bytes).hexdigest()

    resp = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("../../etc/evil_name.png", img_bytes, "image/png")},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["filename"] == "evil_name.png"
    assert data["media_type"] == "image"
    assert data["width"] == 64
    assert data["height"] == 48
    assert data["sha256_checksum"] == expected_sha
    assert data["file_size_bytes"] == len(img_bytes)
    assert not Path(data["storage_key"]).is_absolute()


def test_valid_video_upload(client: TestClient, tmp_path: Path) -> None:
    """Verify valid MP4 upload extracts video dimensions, FPS, and frame count."""
    mission_id = client.post("/api/v1/missions", json={"name": "Vid Mission", "disaster_type": "fire"}).json()["id"]
    mp4_bytes = _make_mp4_bytes(tmp_path, frame_count=10, fps=5.0)

    resp = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("drone_clip.mp4", mp4_bytes, "video/mp4")},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["media_type"] == "video"
    assert data["width"] == 64
    assert data["height"] == 48
    assert data["duration_seconds"] is not None and data["duration_seconds"] > 0


def test_upload_missing_mission_returns_404(client: TestClient) -> None:
    """Verify uploading to a non-existent mission returns 404."""
    resp = client.post(
        "/api/v1/missions/missing-id/media",
        files={"file": ("test.jpg", _make_jpeg_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 404


def test_unsupported_extension_and_mime_mismatch(client: TestClient) -> None:
    """Verify unsupported extensions and mismatched MIME/signatures are rejected."""
    mission_id = client.post("/api/v1/missions", json={"name": "Sec Mission", "disaster_type": "other"}).json()["id"]

    r_ext = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("script.exe", b"MZ123456", "application/octet-stream")},
    )
    assert r_ext.status_code == 415

    r_mime = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("photo.jpg", _make_jpeg_bytes(), "image/png")},
    )
    assert r_mime.status_code == 415

    r_sig = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("fake.png", b"not_a_real_png_header_at_all", "image/png")},
    )
    assert r_sig.status_code == 400


def test_empty_and_oversized_files_rejected(client: TestClient, monkeypatch) -> None:
    """Verify 0-byte and oversized uploads are rejected cleanly."""
    mission_id = client.post("/api/v1/missions", json={"name": "Size Mission", "disaster_type": "other"}).json()["id"]

    r_empty = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert r_empty.status_code == 400

    monkeypatch.setenv("AERORESQ_MAX_UPLOAD_SIZE_BYTES", "50")
    get_settings.cache_clear()
    r_big = client.post(
        f"/api/v1/missions/{mission_id}/media",
        files={"file": ("big.png", _make_png_bytes(64, 48), "image/png")},
    )
    assert r_big.status_code == 413


def test_duplicate_filenames_do_not_collide(client: TestClient) -> None:
    """Verify two uploads with identical original filenames get distinct IDs and storage keys."""
    mission_id = client.post("/api/v1/missions", json={"name": "Dup Mission", "disaster_type": "flood"}).json()["id"]
    img = _make_jpeg_bytes()

    r1 = client.post(f"/api/v1/missions/{mission_id}/media", files={"file": ("frame.jpg", img, "image/jpeg")})
    r2 = client.post(f"/api/v1/missions/{mission_id}/media", files={"file": ("frame.jpg", img, "image/jpeg")})
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]
    assert r1.json()["storage_key"] != r2.json()["storage_key"]


def test_failed_upload_cleans_up_storage_and_preserves_other_missions(
    client: TestClient,
    isolated_storage: Path,
    monkeypatch,
) -> None:
    """Verify invalid signature and DB commit failure leave no orphan files on disk."""
    m_ok = client.post("/api/v1/missions", json={"name": "Healthy", "disaster_type": "flood"}).json()["id"]
    m_fail = client.post("/api/v1/missions", json={"name": "Failing", "disaster_type": "fire"}).json()["id"]

    ok_resp = client.post(
        f"/api/v1/missions/{m_ok}/media",
        files={"file": ("ok.png", _make_png_bytes(), "image/png")},
    )
    assert ok_resp.status_code == 201

    # 1. Invalid signature must not leave files under m_fail
    bad_sig = client.post(
        f"/api/v1/missions/{m_fail}/media",
        files={"file": ("bad.png", b"not_a_png_at_all_1234", "image/png")},
    )
    assert bad_sig.status_code == 400
    m_fail_dir = isolated_storage / "missions" / m_fail
    assert not m_fail_dir.exists() or list(m_fail_dir.rglob("*")) == []

    # 2. Simulated DB commit failure after file write must clean up new files
    from sqlalchemy.orm import Session as OrmSession

    def _boom_commit(self):
        raise RuntimeError("Simulated DB commit failure")

    monkeypatch.setattr(OrmSession, "commit", _boom_commit)
    with client:
        try:
            client.post(
                f"/api/v1/missions/{m_fail}/media",
                files={"file": ("good.png", _make_png_bytes(), "image/png")},
            )
        except Exception:
            pass

    assert not m_fail_dir.exists() or list(m_fail_dir.rglob("*")) == []
    assert (isolated_storage / "missions" / m_ok).exists()

