# AeroResQ AI — Phase 2: FastAPI Backend Report

## 1. Implemented Architecture

The FastAPI backend wraps the Phase 1 `src/detection/` engine without duplicating any detection or visualization logic:

```text
FastAPI App (backend/main.py)
├── GET  /api/health            -> backend/routes/health.py
├── POST /api/detect/image      -> backend/routes/detection.py
├── POST /api/detect/video      -> backend/routes/detection.py
├── GET  /api/outputs/{file_id} -> backend/routes/detection.py
└── Service Layer (backend/services/detection_service.py)
    ├── Singleton HumanDetector (loaded once via lifespan & threading.Lock)
    ├── Upload validation, chunked size-limited temp storage, & cleanup
    └── Calls src.detection.process_image() / src.detection.process_video()
```

---

## 2. Files Created and Modified

### Created
- [backend/__init__.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/__init__.py) — Backend package marker.
- [backend/config.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/config.py) — `BackendSettings` (upload limits, video duration limit, CORS origins, storage paths).
- [backend/schemas.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/schemas.py) — Pydantic response models (`HealthResponse`, `DetectionItem`, `ImageDetectionResponse`, `FrameResult`, `VideoDetectionResponse`).
- [backend/services/__init__.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/services/__init__.py) — Service package marker.
- [backend/services/detection_service.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/services/detection_service.py) — Singleton detector management, upload validation, path-safe output resolution, metadata sanitization, and Phase 1 pipeline integration.
- [backend/routes/__init__.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/routes/__init__.py) — Routes package marker.
- [backend/routes/health.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/routes/health.py) — `GET /api/health`.
- [backend/routes/detection.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/routes/detection.py) — `POST /api/detect/image`, `POST /api/detect/video`, `GET /api/outputs/{file_id}`.
- [backend/main.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/main.py) — FastAPI app, lifespan preloading, CORS middleware, `/docs`, and `/redoc`.
- [tests/test_backend_api.py](file:///c:/GitHub/airoresq-ai-disaster-management/tests/test_backend_api.py) — 9 automated API tests.

### Modified
- [requirements.txt](file:///c:/GitHub/airoresq-ai-disaster-management/requirements.txt) — Added `fastapi==0.165.2`, `uvicorn==0.55.0`, `python-multipart==0.0.34`, and their dependencies.

---

## 3. API Endpoint Documentation

| Method | Path | Description | Response Model |
|---|---|---|---|
| `GET` | `/api/health` | Service status, Python version, singleton model status, CUDA/GPU info | `HealthResponse` |
| `POST` | `/api/detect/image` | Multipart image upload → human detection + annotated image & JSON URLs | `ImageDetectionResponse` |
| `POST` | `/api/detect/video` | Multipart video upload → frame-by-frame detection + annotated MP4 & JSON URLs | `VideoDetectionResponse` |
| `GET` | `/api/outputs/{file_id}` | Retrieve annotated image/video/JSON (`?download=true` forces attachment) | `FileResponse` |
| `GET` | `/docs` | Interactive Swagger UI | HTML |
| `GET` | `/redoc` | ReDoc API reference | HTML |

---

## 4. Request and Response Examples

### `GET /api/health`
```json
{
  "status": "ok",
  "python_version": "3.12.5",
  "model_status": "loaded",
  "model_name": "yolo11n.pt",
  "device": "cuda:0",
  "cuda_available": true,
  "gpu_name": "NVIDIA GeForce RTX 3050 6GB Laptop GPU"
}
```

### `POST /api/detect/image`
- **Request:** `multipart/form-data` with `file=@bus.jpg`
- **Observed Response Summary:** `status: "success"`, `filename: "bus.jpg"`, `total_humans: 4`, `annotated_image_url: "/api/outputs/152d1793f730423eb95801f6dd8f5e8e_annotated.jpg"`, `processing_time_seconds: 1.8501`.

### `POST /api/detect/video`
- **Request:** `multipart/form-data` with `file=@bus_input.mp4`
- **Observed Response Summary:** `status: "success"`, `filename: "bus_input.mp4"`, `total_frames: 10`, `total_detections: 40`, `max_humans_per_frame: 4`, `average_humans_per_frame: 4.0`, `annotated_video_url: "/api/outputs/da1bba042337474481ff2eb50d97e761_annotated.mp4"`, `processing_time_seconds: 1.3091`.

---

## 5. Security Measures

- **File Size Limits:** Chunked streaming upload checks enforce `15 MB` max for images (`AIRORESQ_MAX_IMAGE_BYTES`) and `100 MB` max for videos (`AIRORESQ_MAX_VIDEO_BYTES`), returning HTTP `413` on overflow.
- **Duration Guard:** Videos exceeding `120s` (`AIRORESQ_MAX_VIDEO_SECONDS`) are rejected with HTTP `413` before inference.
- **Extension & Content Validation:** Only supported image/video extensions are accepted; OpenCV decode/open validation rejects corrupt files or unsupported codecs with HTTP `400`.
- **Safe Server-Generated Identifiers:** Uploads and outputs use `uuid.uuid4().hex` filenames; clients cannot specify output paths.
- **Path Traversal Prevention:** `/api/outputs/{file_id}` enforces regex `^[A-Za-z0-9_-]+\.(jpg|jpeg|png|mp4|json)$` and verifies `.resolve().is_relative_to(output_dir.resolve())`.
- **No Internal Path Exposure:** Saved API metadata JSON replaces internal server paths with basenames.
- **Temp Upload Cleanup:** Temporary uploaded files are deleted in `finally:` blocks after processing or on error.
- **Restricted CORS:** Restricted to `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:3000`, `http://127.0.0.1:3000`.

---

## 6. Automated Test Results

Command: `.\.venv\Scripts\python.exe -m pytest -v`

- **Result:** **17 passed in 7.81s** (9 backend tests in `tests/test_backend_api.py` + 8 core engine tests in `tests/test_detection_engine.py`):
  - `test_health_endpoint` — PASSED
  - `test_valid_image_upload_and_outputs` — PASSED
  - `test_invalid_image_upload` — PASSED
  - `test_valid_video_upload_and_outputs` — PASSED
  - `test_invalid_video_upload` — PASSED
  - `test_invalid_output_identifier` — PASSED
  - `test_oversized_upload_rejection` — PASSED
  - `test_cors_configuration` — PASSED
  - `test_swagger_docs_available` — PASSED

---

## 7. Real Image API Test Results

Verified against a live `uvicorn backend.main:app` server (`127.0.0.1:8000`) using `bus.jpg`:
- `POST /api/detect/image` → HTTP `200`, `total_humans: 4`, `processing_time_seconds: 1.8501`.

---

## 8. Real Video API Test Results

Verified against the live `uvicorn` server using `outputs/bus_input.mp4`:
- `POST /api/detect/video` → HTTP `200`, `total_frames: 10`, `total_detections: 40`, `max_humans_per_frame: 4`, `processing_time_seconds: 1.3091`.
- `GET /api/outputs/da1bba042337474481ff2eb50d97e761_annotated.mp4?download=true` → HTTP `200`, `Content-Type: video/mp4`, `524,077` bytes.

---

## 9. GPU Verification

Verified via live `GET /api/health`:
- `device`: `cuda:0`
- `cuda_available`: `True`
- `gpu_name`: `NVIDIA GeForce RTX 3050 6GB Laptop GPU`
- `model_status`: `loaded` (`yolo11n.pt`)

---

## 10. Known Limitations

- **Synchronous Video Processing:** `POST /api/detect/video` runs synchronously within a single HTTP request (guarded by a 120s duration / 100 MB size limit); longer drone videos would benefit from background job queues in future versions.
- **No Persistent Database:** Outputs are stored on disk under `outputs/api/` without database indexing or automatic retention cleanup.
- **No Aerial Drone Footage Tested Yet:** Positive API detections were verified on ground-level `bus.jpg` and `bus_input.mp4`; aerial recall still requires testing on real drone imagery.

---

## 11. Exact Commands to Start the Backend

```powershell
# Start FastAPI development server
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Interactive API docs (when server is running):
# Swagger UI: http://127.0.0.1:8000/docs
# ReDoc:      http://127.0.0.1:8000/redoc
```
