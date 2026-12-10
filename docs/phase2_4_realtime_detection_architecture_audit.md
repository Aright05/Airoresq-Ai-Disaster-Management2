# AeroResQ AI — Phase 2.4 Real-Time Webcam Detection Architecture Audit

**Audit Type:** Read-Only Architecture Audit  
**Scope:** Real-time AI human detection from the laptop webcam (`LiveCameraPage.tsx`, `CameraPreview.tsx`, `detectionApi.ts`, `detection.ts`, `backend/`, `src/detection/`).  
**No source files were modified, no packages installed, and no features implemented.**

---

## 1. Current Codebase Findings

- **Frontend (`LiveCameraPage.tsx`, `CameraPreview.tsx`, `detectionApi.ts`, `detection.ts`):**
  - `LiveCameraPage.tsx` manages `MediaStream` (`videoRef`, `streamRef`), canvas-based JPEG photo capture (`webcam_capture.jpg`), and `MediaRecorder` video recording.
  - `detectionApi.ts` uses `axios` (`API_BASE_URL = http://127.0.0.1:8000`) with `detectImage(file)` and `detectVideo(file)`.
- **Backend (`backend/routes/detection.py`, `backend/services/detection_service.py`):**
  - `POST /api/detect/image` calls `process_image()`, which writes the upload to `uploads/`, runs `HumanDetector.detect()`, draws annotations, writes an annotated `.jpg` and `.json` to `outputs/api/`, and deletes the temp upload.
- **Core AI Engine (`src/detection/detector.py`):**
  - `HumanDetector.detect(image: np.ndarray, confidence_threshold: float | None = None) -> list[Detection]` already operates **in-memory** on a BGR `np.ndarray` without requiring disk files.
  - Measured Phase 1 RTX 3050 6GB GPU performance: **`9.59 ms` average inference (`104.28 FPS`)**, **`70.21 MB` peak VRAM** on `810x1080` input.

---

## 2. Evaluation of Key Technical Questions

### 2.1 Efficient Webcam Frame Capture
- Reuse an offscreen `<canvas>` (created once and stored in a `useRef`) sized to a detection-friendly resolution (e.g., native `videoWidth x videoHeight`, or downscaled to max `640px`–`960px` width since YOLO11n runs at `imgsz=640`).
- Export frame via `canvas.toBlob(..., 'image/jpeg', 0.75)`—fast encoding and small payload (~30–80 KB per frame).

### 2.2 Why Existing `POST /api/detect/image` Should NOT Be Used for Real-Time Loops
- `POST /api/detect/image` performs **4 disk operations per request** (save upload, `cv2.imread`, `cv2.imwrite` annotated JPG, write JSON) and permanently stores 2 files per frame in `outputs/api/`.
- At 15 FPS for 60 seconds, reusing `/api/detect/image` would create **1,800 leftover files** on disk and add unnecessary I/O latency.
- **Conclusion:** A dedicated lightweight in-memory endpoint (`POST /api/detect/frame`) is needed, keeping `POST /api/detect/image` untouched for single-photo captures.

### 2.3 Returning Bounding Boxes, Confidences, and Counts
- The new endpoint decodes JPEG bytes in memory (`np.frombuffer` + `cv2.imdecode`), calls `get_detector().detect(frame)`, and returns JSON without disk writes:
  - `human_count: int`
  - `detections: list[DetectionItem]` (`class_name`, `confidence`, `bbox_xyxy`)
  - `frame_width: int`, `frame_height: int`
  - `inference_time_ms: float`

### 2.4 Overlaying Bounding Boxes on the Live Webcam Preview
- Wrap the `<video>` element in a `relative` container and place a transparent `<canvas>` overlay (`position: absolute; inset: 0; pointer-events: none`) on top.
- Scale `bbox_xyxy` coordinates from `(frame_width, frame_height)` to the rendered `<video>` display rect inside the container, drawing Rescue Mint (`#00BFA6`) boxes, `person 0.89` labels, and a live count badge.
- Clear the overlay `<canvas>` immediately when **Stop AI Detection** or **Stop Camera** is clicked.

### 2.5 Preventing Overlapping Requests & Overload
- Use a strict **sequential in-flight gate** (`inFlightRef = true` before `await`, `false` in `finally`), never `setInterval` firing blind requests.
- Use an `AbortController` to cancel any in-flight request immediately on **Stop AI Detection**, **Stop Camera**, or component unmount.
- Optionally throttle loop cadence (e.g., `requestAnimationFrame` or `setTimeout` after response) so UI rendering stays smooth.

### 2.6 Start/Stop AI Detection, FPS & Latency Measurement, and Cleanup
- **Controls:** `Start AI Detection` (enabled only when camera is `Active` and not recording/processing) and `Stop AI Detection`.
- **Metrics:**
  - **Inference Latency (ms):** Backend `inference_time_ms` + client round-trip `performance.now()` delta.
  - **Effective FPS:** Rolling average over the last N completed frames (`N / elapsed_seconds`).
- **Cleanup:** On `Stop AI Detection`, `Stop Camera`, or unmount, set `detectingRef.current = false`, abort pending `AbortController`, clear the overlay `<canvas>`, and stop `MediaStream` tracks.

### 2.7 Expected Performance on RTX 3050 Laptop GPU (6 GB VRAM)
- YOLO11n inference uses ~`70 MB` VRAM and ~`10 ms` per frame (`>100 FPS` raw model capacity).
- End-to-end sequential HTTP over localhost (canvas JPEG encode + HTTP + `imdecode` + YOLO11n + JSON response) is expected to achieve **~15–30 FPS** comfortably without VRAM pressure.

---

## 3. Approach Comparison

| Criterion | Sequential HTTP (`POST /api/detect/frame`) | WebSocket (`/ws/detect`) |
|---|---|---|
| **Backpressure / Overload Safety** | Built-in: next frame only sent after previous response completes | Requires manual ack-gating or frame-drop queue |
| **Codebase Reuse** | Reuses `axios`, FastAPI `APIRouter`, Pydantic, CORS | Requires new WS endpoint, reconnect logic, binary framing |
| **Dependencies** | Zero new packages | Uses `websockets`, plus client state machine |
| **Localhost Throughput** | ~15–30 FPS (more than sufficient for live preview) | ~25–40 FPS |
| **Error & Abort Handling** | Standard `AbortController` + HTTP status codes | Custom socket close/error recovery |

### Recommendation
**Use Sequential HTTP (`POST /api/detect/frame`).** It is the safest, simplest, and most maintainable approach for the existing React + Axios + FastAPI architecture, prevents request pileups automatically, and keeps all Phase 1/2/3 endpoints intact.

---

## 4. Proposed Architecture Diagram

```text
LiveCameraPage.tsx
  ├── <video ref={videoRef} />  (live MediaStream)
  ├── <canvas ref={overlayRef} /> (transparent bbox + label overlay)
  └── Sequential Loop (while detectingRef.current):
        1. Capture frame to offscreen <canvas> -> JPEG Blob (~50 KB)
        2. POST /api/detect/frame (Axios + AbortController)
        3. Backend: cv2.imdecode(bytes) -> HumanDetector.detect(frame) -> JSON
        4. Draw bbox_xyxy + confidence on overlay <canvas>
        5. Update human_count, latency_ms, rolling FPS
```

---

## 5. Expected API Changes (Future Implementation)

- **New Endpoint:** `POST /api/detect/frame` in `backend/routes/detection.py`
  - Input: `file: UploadFile` (JPEG/PNG frame, max `5 MB`, no disk write)
  - Output (`FrameDetectionResponse` in `backend/schemas.py`):
    - `status: str`
    - `frame_width: int`
    - `frame_height: int`
    - `human_count: int`
    - `detections: list[DetectionItem]`
    - `inference_time_ms: float`
- **No changes** to `/api/health`, `/api/detect/image`, `/api/detect/video`, `/api/outputs/{file_id}`, or `src/detection/detector.py`.

---

## 6. Risks

1. **Aspect Ratio / Letterbox Misalignment:** If `<video>` uses `object-contain` inside a container with a different aspect ratio, bounding boxes drawn over the full container will be offset unless mapped to the actual rendered video rectangle.
2. **Continuous CPU Load from Canvas Encoding:** Encoding full 1080p frames every loop can consume browser main-thread CPU; capping capture width (e.g., `640px`–`960px`) keeps UI responsiveness high.
3. **Concurrent Detection + Recording:** Simultaneous `MediaRecorder` and real-time HTTP detection should be mutually exclusive in the UI to keep controls clear and predictable.

---

## 7. Recommended Implementation Phases

1. **Phase 2.4A (Backend):** Add `FrameDetectionResponse` schema and in-memory `POST /api/detect/frame` endpoint + pytest unit/integration tests.
2. **Phase 2.4B (Frontend):** Add `detectFrame()` to `detectionApi.ts`, overlay `<canvas>` in `CameraPreview.tsx`, and sequential detection loop + FPS/latency HUD in `LiveCameraPage.tsx`.
3. **Phase 2.4C (Verification):** Run `pytest`, `npm run build`, `npm run lint`, and live webcam verification.
