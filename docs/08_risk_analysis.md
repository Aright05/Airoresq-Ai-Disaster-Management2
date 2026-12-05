# 08. Risk Analysis — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design

---

## 1. Technical Risks

| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **TR-01** | **PyTorch / CUDA Version Mismatch on Windows:** Installing GPU PyTorch incorrectly or assuming CUDA is available breaks the backend. | High | High | Design CPU-first (`AERORESQ_DEVICE=cpu` default). Verify CUDA in an isolated check via `/health` and fall back gracefully to CPU. |
| **TR-02** | **FFmpeg Missing or Codec Errors:** Uploaded `.mov`/`.mp4` videos fail to decode if FFmpeg is not on system PATH or uses exotic codecs. | Medium | Medium | Check FFmpeg availability on startup; return clear `422 Unprocessable Entity` errors on unsupported codecs; standardize on H.264 `.mp4` for demos. |
| **TR-03** | **SQLite Locking Under Concurrent Polling:** Background AI job writing detections while React polls status causes `database is locked`. | Medium | Medium | Enable `PRAGMA journal_mode=WAL;` and execute AI jobs sequentially via a single job queue. |
| **TR-04** | **Tight Coupling Between Pipelines:** Changes to human detection break damage detection. | Low | High | Enforce separate packages (`ai_pipelines/human_detection` and `ai_pipelines/damage_detection`) with independent schemas and endpoints. |

---

## 2. Dataset & AI Research Limitations

| Risk ID | Limitation Description | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **DR-01** | **Satellite-to-Drone Domain Gap (xBD):** xBD contains top-down satellite imagery with pre/post pairs, whereas drones capture oblique, high-resolution, post-disaster-only views. | High | Do not rely on xBD alone for drone inference. Prioritize drone-native datasets (RescueNet, FloodNet, VisDrone, HERIDAL) and clearly document domain gaps. |
| **DR-02** | **Small Object / Occlusion Blindness:** Survivors in high-altitude footage may be <20 px or obscured by rubble/trees, causing false negatives. | High | Use aerial-trained weights, test tiled/SAHI inference on static frames, and tune confidence thresholds for high recall during survivor search. |
| **DR-03** | **Class Imbalance in Damage Severity:** `minor_damage` and `destroyed` often have far fewer samples than `no_damage`. | Medium | Evaluate with `Macro-F1` and per-class confusion matrices rather than overall accuracy; apply class weighting or focal loss if needed. |
| **DR-04** | **Dataset Licensing Restrictions:** Some datasets (e.g., xBD, SeaDronesSee) restrict commercial use or require registration. | Low | Use datasets strictly for academic/non-commercial B.Tech research; do not redistribute raw dataset files in the Git repository. |

---

## 3. Hardware Limitations (6 GB VRAM / 16 GB RAM)

| Risk ID | Limitation Description | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **HR-01** | **VRAM Exhaustion (OOM) on RTX 3050 6 GB:** Large models (`YOLOv8l/x`), large batch sizes, or 4K input tensors crash CUDA. | High | Restrict local models to nano/small variants (`YOLOv8n/s`), `imgsz=640`, `batch=1–4`, FP16 (`amp=True`), and sequential job execution. |
| **HR-02** | **Slow CPU Inference on Long Videos:** Running inference on every frame of a 30 FPS, 5-minute video (9,000 frames) on CPU is too slow. | High | Sample videos at `1.0 FPS` (or `0.5 FPS`) via FFmpeg before inference, reducing 9,000 frames to 300 frames. |
| **HR-03** | **System RAM Pressure (16 GB):** Loading multiple models + Vite dev server + browser + IDE simultaneously can cause swapping. | Medium | Lazy-load AI models only when a job runs, and unload/clear cache between Pipeline A and Pipeline B jobs. |

---

## 4. Geolocation Uncertainty

| Risk ID | Uncertainty Description | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **GR-01** | **Missing EXIF / Telemetry:** Publicly downloaded disaster drone clips often have stripped metadata. | High | Never fabricate coordinates. Tag as `UNAVAILABLE` (`null` lat/lon) or `MISSION_FALLBACK` (with explicit warning) and list in the unmapped panel. |
| **GR-02** | **Drone Position vs. Target Ground Position:** Drone GPS records where the aircraft is, not the exact ground coordinates of a building/person seen at an oblique angle. | Medium | Explicitly label map markers as *aircraft capture location / approximate area* rather than surveyed target coordinates. |

---

## 5. Operational & Safety Limitations

1. **Decision-Support Only:** AeroResQ is an academic software prototype. AI detections (both false positives and false negatives) must **never** be used as the sole basis for life-safety rescue decisions without human operator verification.
2. **No Real-Time Guarantee:** Post-flight batch processing latency on CPU/laptop hardware is unsuitable for real-time collision avoidance or live tactical dispatch.
3. **Environmental Sensitivity:** Smoke, night/low-light, heavy rain, and glare severely degrade RGB computer vision performance; thermal/IR sensors are outside the current scope.
