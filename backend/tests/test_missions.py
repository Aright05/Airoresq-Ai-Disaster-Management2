"""Tests for Mission CRUD API endpoints."""

from io import BytesIO
import time

from fastapi.testclient import TestClient
from PIL import Image

from app.utils.file_storage import resolve_storage_path


def test_create_and_retrieve_mission(client: TestClient) -> None:
    """Verify mission creation returns 201 and GET by ID returns summary counts."""
    payload = {
        "name": "Coastal Flood Survey",
        "disaster_type": "flood",
        "description": "Post-storm aerial survey",
        "base_latitude": 13.0827,
        "base_longitude": 80.2707,
        "location_label": "Sector 4",
    }
    create_resp = client.post("/api/v1/missions", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["name"] == payload["name"]
    assert created["disaster_type"] == "flood"
    assert "id" in created

    get_resp = client.get(f"/api/v1/missions/{created['id']}")
    assert get_resp.status_code == 200
    detail = get_resp.json()
    assert detail["id"] == created["id"]
    assert detail["summary"] == {
        "media_count": 0,
        "job_count": 0,
        "human_detection_count": 0,
        "damage_detection_count": 0,
        "report_count": 0,
    }


def test_list_missions_newest_first(client: TestClient) -> None:
    """Verify mission listing returns all missions sorted newest first."""
    first = client.post("/api/v1/missions", json={"name": "First Mission", "disaster_type": "earthquake"}).json()
    time.sleep(0.02)
    second = client.post("/api/v1/missions", json={"name": "Second Mission", "disaster_type": "fire"}).json()

    list_resp = client.get("/api/v1/missions")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 2
    assert items[0]["id"] == second["id"]
    assert items[1]["id"] == first["id"]


def test_duplicate_mission_names_allowed(client: TestClient) -> None:
    """Verify duplicate mission names are permitted with distinct UUIDs."""
    r1 = client.post("/api/v1/missions", json={"name": "Same Name", "disaster_type": "other"})
    r2 = client.post("/api/v1/missions", json={"name": "Same Name", "disaster_type": "other"})
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]


def test_delete_mission_and_404_afterward(client: TestClient) -> None:
    """Verify DELETE returns 204 and subsequent GET/DELETE returns 404."""
    created = client.post("/api/v1/missions", json={"name": "Temp Mission", "disaster_type": "cyclone"}).json()
    mission_id = created["id"]

    del_resp = client.delete(f"/api/v1/missions/{mission_id}")
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/v1/missions/{mission_id}")
    assert get_resp.status_code == 404

    del_again = client.delete(f"/api/v1/missions/{mission_id}")
    assert del_again.status_code == 404


def test_invalid_mission_inputs_return_422(client: TestClient) -> None:
    """Verify validation for disaster_type, lat/lon bounds, pairing, and required fields."""
    # Invalid disaster type
    r = client.post("/api/v1/missions", json={"name": "Bad Type", "disaster_type": "meteor"})
    assert r.status_code == 422

    # Invalid latitude
    r = client.post(
        "/api/v1/missions",
        json={"name": "Bad Lat", "disaster_type": "flood", "base_latitude": 95.0, "base_longitude": 10.0},
    )
    assert r.status_code == 422

    # Invalid longitude
    r = client.post(
        "/api/v1/missions",
        json={"name": "Bad Lon", "disaster_type": "flood", "base_latitude": 10.0, "base_longitude": -185.0},
    )
    assert r.status_code == 422

    # Unpaired latitude without longitude
    r = client.post(
        "/api/v1/missions",
        json={"name": "Half Coords", "disaster_type": "flood", "base_latitude": 10.0},
    )
    assert r.status_code == 422

    # Missing required name / blank name
    r = client.post("/api/v1/missions", json={"disaster_type": "flood"})
    assert r.status_code == 422

    r = client.post("/api/v1/missions", json={"name": "   ", "disaster_type": "flood"})
    assert r.status_code == 422


def test_delete_mission_cleans_up_only_its_storage_directory(client: TestClient) -> None:
    """Verify deleting a mission removes its disk directory while preserving other missions."""
    m1 = client.post("/api/v1/missions", json={"name": "Mission One", "disaster_type": "flood"}).json()["id"]
    m2 = client.post("/api/v1/missions", json={"name": "Mission Two", "disaster_type": "fire"}).json()["id"]

    buf = BytesIO()
    Image.new("RGB", (32, 32), color=(10, 20, 30)).save(buf, format="PNG")
    png_bytes = buf.getvalue()

    client.post(f"/api/v1/missions/{m1}/media", files={"file": ("a.png", png_bytes, "image/png")})
    client.post(f"/api/v1/missions/{m2}/media", files={"file": ("b.png", png_bytes, "image/png")})

    m1_dir = resolve_storage_path(f"missions/{m1}")
    m2_dir = resolve_storage_path(f"missions/{m2}")
    assert m1_dir.exists()
    assert m2_dir.exists()

    del_resp = client.delete(f"/api/v1/missions/{m1}")
    assert del_resp.status_code == 204
    assert not m1_dir.exists()
    assert m2_dir.exists()
    assert len(client.get(f"/api/v1/missions/{m2}/media").json()) == 1


def test_delete_mission_without_storage_directory_succeeds(client: TestClient) -> None:
    """Verify deleting a mission that never had uploaded files succeeds cleanly."""
    m = client.post("/api/v1/missions", json={"name": "No Files", "disaster_type": "other"}).json()["id"]
    assert not resolve_storage_path(f"missions/{m}").exists()
    assert client.delete(f"/api/v1/missions/{m}").status_code == 204

