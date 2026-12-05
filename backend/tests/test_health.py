"""Tests for the hardware-aware health check endpoint."""

import builtins

from fastapi.testclient import TestClient


def test_health_endpoint_returns_ok(client: TestClient) -> None:
    """Verify /api/v1/health returns 200 and expected fields."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "aeroresq-backend"
    assert isinstance(data["python_version"], str) and len(data["python_version"]) > 0
    assert data["active_device"] in {"cpu", "cuda:0"}
    assert isinstance(data["cuda_available"], bool)
    assert isinstance(data["ffmpeg_available"], bool)


def test_health_handles_missing_pytorch_safely(client: TestClient, monkeypatch) -> None:
    """Ensure missing optional PyTorch reports null version and cuda_available=false."""
    real_import = builtins.__import__

    def _mock_import(name, *args, **kwargs):
        if name == "torch":
            raise ImportError("Simulated missing torch")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _mock_import)

    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["pytorch_version"] is None
    assert data["cuda_available"] is False
    assert data["active_device"] == "cpu"


def test_health_reports_ffmpeg_boolean(client: TestClient, monkeypatch) -> None:
    """Ensure FFmpeg check uses shutil.which safely without failing."""
    monkeypatch.setattr("app.api.routes.health.shutil.which", lambda _cmd: None)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["ffmpeg_available"] is False
