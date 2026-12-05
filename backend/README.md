# AeroResQ Backend (Phase 1)

FastAPI + SQLAlchemy 2.x + SQLite backend for the **AeroResQ** disaster management prototype.

---

## 1. Backend Overview

Phase 1 provides the modular backend foundation:
- FastAPI application with configurable CORS (`http://localhost:5173` for Vite) and sanitized error handlers.
- SQLite database with SQLAlchemy 2.x ORM models for all 7 documented tables (`missions`, `uploaded_media`, `processing_jobs`, `detection_locations`, `human_detections`, `damage_detections`, `reports`).
- SQLite `PRAGMA foreign_keys=ON` and `PRAGMA journal_mode=WAL` enabled on every connection.
- Hardware-aware `/api/v1/health` endpoint (safely probes optional PyTorch/CUDA and FFmpeg without requiring them).
- Mission CRUD endpoints (`/api/v1/missions`).

---

## 2. Python Environment Setup

From the `backend/` directory on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

---

## 3. Dependency Installation

```powershell
python -m pip install -r requirements.txt
```

*(Note: AI libraries such as PyTorch, Ultralytics, OpenCV, and FFmpeg bindings are intentionally excluded in Phase 1.)*

---

## 4. Environment Configuration

Copy `.env.example` to `.env` (optional; defaults work out of the box):

```powershell
Copy-Item .env.example .env
```

Key variables:
- `AERORESQ_DATABASE_URL`: Defaults to `sqlite:///./data/aeroresq.db`
- `AERORESQ_CORS_ORIGINS`: Defaults to `http://localhost:5173`
- `AERORESQ_DEVICE`: Defaults to `cpu`

---

## 5. Database Initialization

Tables are created automatically when the FastAPI server starts, or can be initialized manually:

```powershell
python -m app.db.init_db
```

---

## 6. Server Startup

Run from the `backend/` directory:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 7. API Endpoint List (Phase 1)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service status, Python version, optional PyTorch/CUDA & FFmpeg availability |
| `POST` | `/api/v1/missions` | Create a new disaster mission (`201 Created`) |
| `GET` | `/api/v1/missions` | List all missions sorted newest first (`200 OK`) |
| `GET` | `/api/v1/missions/{mission_id}` | Get mission details and summary counts (`200 OK` / `404`) |
| `DELETE` | `/api/v1/missions/{mission_id}` | Delete a mission and cascade child records (`204 No Content` / `404`) |

---

## 8. Swagger UI

Once the server is running, open:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

---

## 9. Testing Instructions

Run the automated Pytest suite from the `backend/` directory:

```powershell
pytest tests -v
```

Tests run against an isolated temporary SQLite database per test (`tmp_path`) and clean up automatically.

---

## 10. Troubleshooting

- **`ModuleNotFoundError: No module named 'app'`:** Make sure you run `uvicorn` and `python -m app.db.init_db` from inside the `backend/` directory.
- **PowerShell execution policy blocks `Activate.ps1`:** Run `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` directly without activating, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **`ffmpeg_available: false` in `/api/v1/health`:** Expected in Phase 1 if FFmpeg is not yet installed on Windows `PATH` (required starting in Phase 2).
