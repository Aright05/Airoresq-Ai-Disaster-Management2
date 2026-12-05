"""Tests for mission media listing isolation."""

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (32, 32), color=(0, 255, 0)).save(buf, format="PNG")
    return buf.getvalue()


def test_mission_media_listing_isolated_by_mission(client: TestClient) -> None:
    """Verify GET /missions/{id}/media returns only media for that mission."""
    m1 = client.post("/api/v1/missions", json={"name": "Mission 1", "disaster_type": "flood"}).json()["id"]
    m2 = client.post("/api/v1/missions", json={"name": "Mission 2", "disaster_type": "fire"}).json()["id"]

    client.post(f"/api/v1/missions/{m1}/media", files={"file": ("m1_a.png", _png_bytes(), "image/png")})
    client.post(f"/api/v1/missions/{m1}/media", files={"file": ("m1_b.png", _png_bytes(), "image/png")})
    client.post(f"/api/v1/missions/{m2}/media", files={"file": ("m2_a.png", _png_bytes(), "image/png")})

    r1 = client.get(f"/api/v1/missions/{m1}/media")
    r2 = client.get(f"/api/v1/missions/{m2}/media")
    assert r1.status_code == 200 and r2.status_code == 200
    assert len(r1.json()) == 2
    assert len(r2.json()) == 1
    assert all(item["mission_id"] == m1 for item in r1.json())
    assert all(item["mission_id"] == m2 for item in r2.json())


def test_list_media_missing_mission_returns_404(client: TestClient) -> None:
    """Verify listing media for a missing mission returns 404."""
    resp = client.get("/api/v1/missions/non-existent/media")
    assert resp.status_code == 404
