# AeroResQ AI — Phase 2.4.1: Backend Real-Time Frame Detection API Report

## 1. Endpoint Details

- **Method & Path:** `POST /api/detect/frame`
- **Input:** `multipart/form-data` with `file` (`.jpg` / `.jpeg`, `image/jpeg`, max `5 MB` configurable via `AIRORESQ_MAX_FRAME_BYTES`)
- **Processing:**
  - Reads frame bytes into memory (never writes to `uploads/` or `outputs/api/`).
  - Decodes JPEG bytes with `cv2.imdecode(np.frombuffer(...), cv2.IMREAD_COLOR)` inside Starlette's threadpool (`run_in_threadpool`) so the FastAPI event loop is not blocked.
  - Serializes access to the shared singleton `HumanDetector` using `_inference_lock` (`threading.Lock`) and runs `detector.detect(frame)` on `cuda:0`.

---

## 2. Files Modified & Created

### Modified
- [backend/config.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/config.py) — Added `max_frame_size_bytes` (`5 MB` default, `AIRORESQ_MAX_FRAME_BYTES`).
- [backend/schemas.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/schemas.py) — Added `FrameDetectionResponse`.
- [backend/services/detection_service.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/services/detection_service.py) — Added `_inference_lock`, `_infer_frame_sync()`, and `detect_frame_bytes()`.
- [backend/routes/detection.py](file:///c:/GitHub/airoresq-ai-disaster-management/backend/routes/detection.py) — Added `POST /api/detect/frame`.
- [tests/test_backend_api.py](file:///c:/GitHub/airoresq-ai-disaster-management/tests/test_backend_api.py) — Added 3 frame-detection tests (`test_valid_frame_detection_without_disk_writes`, `test_invalid_and_empty_frame_uploads`, `test_oversized_frame_rejection`).

### Created
- [docs/phase2_4_1_backend_frame_api_report.md](file:///c:/GitHub/airoresq-ai-disaster-management/docs/phase2_4_1_backend_frame_api_report.md) — This report.

*(No frontend files or YOLO model/pipeline files were modified.)*

---

## 3. Response Schema (`FrameDetectionResponse`)

```json
{
  "status": "success",
  "frame_width": 810,
  "frame_height": 1080,
  "human_count": 4,
  "detections": [
    {
      "class_name": "person",
      "confidence": 0.8881,
      "bbox_xyxy": [671.02, 394.84, 809.81, 878.72]
    }
  ],
  "inference_time_ms": 38.06
}
```

---

## 4. Automated Test Results

Command: `.\.venv\Scripts\python.exe -m pytest -v`

- **Result:** **20 passed, 1 warning in 7.66s**
  - `12` backend API tests in `tests/test_backend_api.py` (including valid frame with zero disk writes, empty/corrupt/non-JPEG `400` rejections, oversized `413` rejection, and all existing image/video/health/CORS/Swagger tests).
  - `8` core AI engine tests in `tests/test_detection_engine.py`.

---

## 5. Live API Smoke Test & Measured Performance

Executed against live `uvicorn backend.main:app` (`127.0.0.1:8000`, `cuda:0` on NVIDIA GeForce RTX 3050 6GB Laptop GPU) using `bus.jpg` (`810x1080` JPEG):

- **Warmup Request:** HTTP `200`, `human_count: 4`, `inference_time_ms: 1793.12 ms` (initial CUDA warmup).
- **10-Frame Sequential HTTP Benchmark:**
  - **Average Inference Latency:** `38.06 ms`
  - **Total Elapsed (10 HTTP POSTs):** `0.433 s`
  - **Measured Sequential Throughput:** **`23.10 FPS`**

---

## 6. Known Limitations

- **First-Frame CUDA Warmup:** The first inference after server startup takes ~`1.8s` due to CUDA/PyTorch kernel initialization before settling to ~`38 ms`.
- **Serialized Model Lock:** `_inference_lock` prevents unsafe concurrent access to the shared `HumanDetector` instance, which means concurrent frame streams queue sequentially on the single GPU model.
- **JPEG Only:** `POST /api/detect/frame` accepts `.jpg` / `.jpeg` frames only; use `POST /api/detect/image` for `.png`, `.bmp`, or `.webp`.
