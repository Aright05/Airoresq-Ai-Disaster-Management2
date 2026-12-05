# 01. Project Requirements — AeroResQ

**Project Title:** AI-Powered Drone-Based Disaster Management System  
**Codename:** AeroResQ  
**Phase:** Phase 0 — Requirement Analysis and System Design  
**Target Audience:** B.Tech CSE Final-Year Project Team, Academic Evaluators, and Technical Reviewers

---

## 1. Problem Statement

During natural or man-made disasters (earthquakes, floods, landslides, building collapses), first responders face severe time constraints and limited situational awareness. Unmanned Aerial Vehicles (UAVs / drones) can capture high-resolution aerial images and video over hazardous or inaccessible zones much faster than ground teams. However, manually reviewing hours of raw drone footage is slow, error-prone, and cognitively exhausting for human operators.

**AeroResQ** addresses this bottleneck by providing a modular, research-oriented software prototype that processes *existing* aerial drone imagery and video to:
1. Flag potential human survivors for human-in-the-loop verification.
2. Identify buildings and infrastructure and assess structural damage where supported by a trained model and labeled dataset.
3. Associate detections with geographical coordinates when reliable GPS or mission metadata is available, while remaining transparent when location data is missing or uncertain.

> **Important Boundary:** AeroResQ is a **decision-support software prototype** for post-flight / recorded media analysis. It does not build or control physical drone hardware, nor does it replace certified rescue personnel.

---

## 2. Project Objectives

1. **Modular Dual-Pipeline Analysis:** Design and build two independent, decoupled computer vision pipelines:
   - **Pipeline A (Human Detection):** Detect and track potential human survivors in aerial footage with bounding boxes and confidence scores.
   - **Pipeline B (Infrastructure Damage Detection):** Detect buildings/infrastructure and classify damage severity *only* when backed by an appropriate labeled dataset and trained/fine-tuned model.
2. **CPU-First, Hardware-Aware Execution:** Ensure the entire backend and inference workflow runs reliably on a standard CPU environment (Windows 64-bit, Python 3.12.5, 16 GB RAM), with optional NVIDIA GPU acceleration (RTX 3050 Laptop, 6 GB VRAM) verified independently.
3. **Honest Geolocation & Mapping:** Display detections on an interactive OpenStreetMap/Leaflet map using verified EXIF GPS, telemetry logs (SRT/CSV/JSON), or mission-level fallback coordinates—never fabricating precise coordinates.
4. **Human-in-the-Loop Verification & Reporting:** Provide an intuitive web dashboard (React + TypeScript + Recharts + Leaflet) where operators can review detections, verify survivor candidates, filter by confidence/severity, and export structured mission reports.
5. **Engineering Rigor & Testability:** Maintain clean separation of concerns, strict schema validation (Pydantic), persistent storage (SQLite + SQLAlchemy), and automated tests (Pytest, Vitest, React Testing Library).

---

## 3. Project Scope

### In Scope
- Web-based mission management dashboard (create, list, inspect, delete missions).
- Upload and ingestion of existing drone images (`.jpg`, `.png`) and videos (`.mp4`, `.mov`, `.avi`), plus optional telemetry sidecar files (`.srt`, `.csv`, `.json`).
- Frame extraction and metadata parsing using FFmpeg and OpenCV.
- Asynchronous/background job execution for Pipeline A and Pipeline B independently.
- Interactive visualization of bounding boxes, confidence scores, damage categories (when supported), timeline analytics (Recharts), and geographic markers (Leaflet + OpenStreetMap).
- Human verification workflow (mark detection as `confirmed`, `rejected`, or `unreviewed`).
- Exportable mission summary reports (JSON / Markdown / printable summary).

### Out of Scope (Non-Goals)
- Designing, assembling, or flying physical drone hardware or flight controllers (PX4/ArduPilot).
- Real-time onboard edge inference or live video streaming from a flying UAV.
- Autonomous rescue dispatch without human operator confirmation.
- Claiming production-grade medical or structural engineering certification.
- Training massive foundation models from scratch (constrained by 6 GB VRAM).

---

## 4. Functional Requirements

| ID | Category | Requirement Description | Priority |
| :--- | :--- | :--- | :--- |
| **FR-01** | Mission Management | Users shall be able to create a disaster mission with a name, description, disaster type, optional base coordinates, and timestamp. | Must Have |
| **FR-02** | Media Upload | Users shall be able to upload aerial images, videos, and optional telemetry files (`.srt`/`.csv`/`.json`) linked to a mission. | Must Have |
| **FR-03** | Media Inspection | The system shall extract basic media metadata (resolution, duration, FPS, frame count, EXIF GPS if present) upon upload. | Must Have |
| **FR-04** | Frame Sampling | For video files, the system shall extract frames at a configurable sampling rate (e.g., 1 FPS) using FFmpeg/OpenCV to keep CPU/VRAM usage bounded. | Must Have |
| **FR-05** | Pipeline A Execution | Users shall be able to trigger **Human Detection (Pipeline A)** independently on uploaded media or a mission. | Must Have |
| **FR-06** | Human Tracking | Pipeline A shall assign candidate tracking IDs across consecutive sampled video frames so the same person is not counted repeatedly without context. | Should Have |
| **FR-07** | Pipeline B Execution | Users shall be able to trigger **Infrastructure Damage Detection (Pipeline B)** independently on uploaded media or a mission. | Must Have |
| **FR-08** | Severity Honesty | Pipeline B shall output damage severity classes *only* if the loaded model weights were trained on a damage-labeled dataset; otherwise, it shall clearly report structural/building detections without fabricating severity. | Must Have |
| **FR-09** | Job Status Tracking | Users shall be able to monitor processing job states (`queued`, `running`, `completed`, `failed`) and progress percentages. | Must Have |
| **FR-10** | Interactive Review | Users shall be able to view annotated frames/images with bounding boxes, confidence scores, and toggle between Pipeline A and Pipeline B overlays. | Must Have |
| **FR-11** | Human Verification | Operators shall be able to update the verification status (`unreviewed`, `confirmed`, `false_positive`) of any detection. | Should Have |
| **FR-12** | Geospatial Mapping | The system shall plot detections on a Leaflet + OpenStreetMap map when reliable GPS/telemetry or mission coordinates exist, clearly distinguishing exact GPS vs. mission-area fallback. | Must Have |
| **FR-13** | Analytics Dashboard | The frontend shall display summary charts (detections over time, confidence distribution, damage breakdown) using Recharts. | Should Have |
| **FR-14** | Report Generation | Users shall be able to generate and retrieve a structured mission report summarizing verified findings, media processed, and geolocation caveats. | Must Have |

---

## 5. Non-Functional Requirements

| ID | Category | Requirement Description |
| :--- | :--- | :--- |
| **NFR-01** | Hardware Compatibility | Must run end-to-end on CPU-only PyTorch (Windows 64-bit, Python 3.12.5, 16 GB RAM). Optional CUDA execution on RTX 3050 (6 GB VRAM) must be configurable via environment/device selection without breaking CPU execution. |
| **NFR-02** | Modularity | Pipeline A and Pipeline B must be separate Python packages/services with independent model loaders, configuration, and output schemas. |
| **NFR-03** | Responsiveness | The FastAPI server must remain responsive during AI inference by offloading heavy processing to background jobs rather than blocking HTTP request threads. |
| **NFR-04** | Memory Safety | Video frame extraction and batch inference must process frames sequentially or in small batches (e.g., batch size 1–4) to prevent out-of-memory (OOM) errors within 6 GB VRAM / 16 GB RAM. |
| **NFR-05** | Data Integrity | All API inputs/outputs must be validated with Pydantic; database relationships must enforce foreign key constraints in SQLite. |
| **NFR-06** | Transparency | The UI and reports must explicitly display confidence thresholds, model identifiers, and geolocation precision levels (`EXACT_FRAME_GPS`, `INTERPOLATED_TELEMETRY`, `MISSION_FALLBACK`, `UNAVAILABLE`). |
| **NFR-07** | Testability | Backend services and APIs must have unit/integration tests via Pytest; frontend components must have unit tests via Vitest and React Testing Library. |

---

## 6. Assumptions and Limitations

### Assumptions
1. **Pre-recorded Media:** Input footage is already captured and transferred to the user's workstation; no live drone radio link is required.
2. **Standard Formats:** Uploaded videos are in standard codecs readable by FFmpeg/OpenCV (e.g., H.264 `.mp4`), and images are standard `.jpg`/`.png`.
3. **Optional Telemetry:** Drone telemetry (GPS coordinates, altitude, timestamp) may or may not be present in EXIF tags or sidecar files (`.srt`/`.csv`).
4. **Human Operator in the Loop:** A human analyst reviews AI outputs before any real-world action is taken.

### Limitations
1. **Domain Gap:** Standard pretrained object detectors (e.g., COCO-pretrained YOLO) are trained on ground-level photos, not top-down/oblique aerial views, and **cannot** classify structural building damage without fine-tuning on aerial disaster datasets.
2. **Small Object Challenge:** Humans viewed from high-altitude drones occupy very few pixels, increasing false negatives and lowering confidence scores.
3. **Hardware Ceiling:** With 6 GB VRAM and 16 GB system RAM, training large models or running high-resolution (4K) multi-frame batches simultaneously is infeasible; lightweight architectures and downscaled/tiled inference are required.
4. **Geolocation Uncertainty:** Without per-frame GPS and camera gimbal metadata (pitch, yaw, FOV, altitude), a bounding box in an image cannot be mapped to an exact ground coordinate—only to the drone's approximate position or the mission's general area.
