# 02. System Architecture — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Architectural Style:** Modular Monolith (Layered Backend + Independent AI Pipeline Modules + SPA Frontend)

---

## 1. High-Level Architecture Overview

AeroResQ is designed as a clean, three-tier modular system:
1. **Presentation Layer (Frontend SPA):** Built with React, Vite, TypeScript, Tailwind CSS, Recharts, and Leaflet (OpenStreetMap). It communicates with the backend exclusively via RESTful JSON APIs and static media URLs.
2. **Application & Orchestration Layer (Backend API):** Built with Python, FastAPI, Pydantic, and SQLAlchemy over SQLite. It handles mission CRUD, media ingestion, FFmpeg/OpenCV preprocessing, background job scheduling, geolocation association, and report generation.
3. **AI Inference Layer (Two Independent Pipelines):**
   - **Pipeline A (`ai_pipelines/human_detection`):** Dedicated to aerial human detection and cross-frame candidate tracking.
   - **Pipeline B (`ai_pipelines/damage_detection`):** Dedicated to building/infrastructure detection and damage severity classification (when supported by trained weights).

### Why Modular Monolith?
For a B.Tech final-year team running on a single Windows laptop (16 GB RAM, 6 GB VRAM), deploying microservices (Docker + Kafka + Redis + separate GPU containers) adds unnecessary operational overhead and memory consumption. A **modular monolith** keeps everything in one FastAPI process with a clean internal interface, background worker queue (`BackgroundTasks` or a lightweight thread/process worker), and strict module boundaries—making it easy to test, debug, and even split into microservices later if needed.

---

## 2. Component Responsibilities

| Component | Technology | Responsibilities |
| :--- | :--- | :--- |
| **Web Dashboard** | React, Vite, TS, Tailwind | Mission workspace, media uploader, job progress polling, bounding box canvas overlay, verification controls. |
| **Map & Analytics** | Leaflet, OSM, Recharts | Plotting verified/candidate detections with precision badges; rendering confidence histograms and timeline charts. |
| **API Gateway / Routers** | FastAPI, Pydantic | Request validation, response serialization, error handling, serving annotated/sampled frames. |
| **Media & Telemetry Service** | FFmpeg, OpenCV, Pillow | Extracting video frames at target FPS, reading EXIF GPS, parsing `.srt`/`.csv`/`.json` telemetry logs. |
| **Job Orchestrator** | FastAPI / Python Worker | Managing `ProcessingJob` lifecycle (`queued` → `running` → `completed`/`failed`), enforcing sequential GPU/CPU execution so VRAM is not exhausted. |
| **Pipeline A (Human)** | PyTorch, YOLO, OpenCV | Running aerial person detector, applying confidence threshold, tracking candidate IDs across sampled frames. |
| **Pipeline B (Damage)** | PyTorch, YOLO / Classifier | Detecting buildings/structures, running damage classification *only* if a damage-trained model is loaded, outputting severity & confidence. |
| **Persistence Layer** | SQLite, SQLAlchemy | Storing missions, media records, jobs, detections, locations, and generated reports. |

---

## 3. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React + Vite + TypeScript)"]
        UI["Mission & Upload UI"]
        Canvas["Detection Overlay Viewer"]
        Charts["Analytics (Recharts)"]
        Map["Map View (Leaflet + OSM)"]
    end

    subgraph Backend["Backend Server (FastAPI + Python 3.12)"]
        API["REST API Routers (Pydantic)"]
        JobMgr["Job Orchestrator (Sequential Queue)"]
        MediaSvc["Media & Telemetry Service (FFmpeg + OpenCV)"]
        GeoSvc["Geolocation Associator"]
        ReportSvc["Report Generator"]
        DB[("SQLite Database (SQLAlchemy)")]
        Storage[("Local File Storage (Media & Frames)")]
    end

    subgraph AI["Independent AI Pipelines (CPU-First / Optional CUDA)"]
        PipeA["Pipeline A: Human Detection & Tracking"]
        PipeB["Pipeline B: Infrastructure Damage Detection"]
    end

    UI -->|HTTP JSON / Multipart| API
    Canvas -->|GET Detections & Frames| API
    Charts -->|GET Analytics| API
    Map -->|GET GeoJSON / Locations| API

    API --> MediaSvc
    API --> JobMgr
    API --> ReportSvc
    API <--> DB

    MediaSvc -->|Save Media & Frames| Storage
    MediaSvc -->|Parsed Telemetry| GeoSvc

    JobMgr -->|Trigger Job A| PipeA
    JobMgr -->|Trigger Job B| PipeB

    PipeA -->|Read Frames| Storage
    PipeB -->|Read Frames| Storage

    PipeA -->|Human Detections| GeoSvc
    PipeB -->|Damage Detections| GeoSvc
    GeoSvc -->|Persist Locations| DB
    ReportSvc -->|Read Detections & Locations| DB
```

---

## 4. End-to-End Data Flow Diagram

```mermaid
flowchart LR
    U["Operator"] -->|1. Create Mission & Upload Media| API["FastAPI Endpoint"]
    API -->|2. Store Raw File| FS["Local Storage"]
    API -->|3. Extract Metadata & Sample Frames| FF["FFmpeg / OpenCV"]
    FF -->|4. Save Sampled Frames| FS
    FF -->|5. Extract EXIF / SRT GPS| TLM["Telemetry Parser"]

    U -->|6. Start Pipeline A or B| JOB["Job Orchestrator"]
    JOB -->|7a. Run Pipeline A| PA["Human Detector + Tracker"]
    JOB -->|7b. Run Pipeline B| PB["Damage Detector"]

    PA -->|8a. BBoxes + Conf + Track ID| GEO["Geolocation Associator"]
    PB -->|8b. BBoxes + Conf + Severity| GEO
    TLM -->|9. Frame Timestamps & GPS| GEO

    GEO -->|10. Save Detections + Precision Tag| DB[("SQLite DB")]
    DB -->|11. Query Results| UI["React Dashboard + Leaflet + Recharts"]
```

---

## 5. Communication Between Components

### 5.1 Frontend ↔ Backend
- **Protocol:** HTTP/1.1 REST over `localhost` (development) using JSON payloads and `multipart/form-data` for media uploads.
- **Polling for Long-Running Jobs:** Because AI inference on video takes seconds to minutes on CPU/laptop GPU, `POST /api/v1/jobs/...` returns immediately with HTTP `202 Accepted` and a `job_id`. The frontend polls `GET /api/v1/jobs/{job_id}` every 2–3 seconds until status becomes `completed` or `failed`.
- **Static Frame Serving:** Sampled video frames and uploaded images are served via a dedicated FastAPI endpoint or static mount (e.g., `/api/v1/media/{media_id}/frames/{frame_index}`) so the React canvas can draw bounding boxes dynamically on the client without duplicating annotated image files on disk.

### 5.2 Backend ↔ AI Pipelines
- **Strict Interface Contract:** Each pipeline exposes a clean Python interface (e.g., `run_inference(frame_paths, config) -> PipelineResult`) using Pydantic/dataclass schemas.
- **No Cross-Pipeline Coupling:** Pipeline A never imports from Pipeline B, and Pipeline B never imports from Pipeline A. They share only lightweight core utilities (e.g., `device_selector.py` for CPU/CUDA detection and `schemas.py` for common bounding box structures).
- **Resource Guard:** The Job Orchestrator executes heavy AI jobs sequentially (one pipeline job at a time) to guarantee that CPU RAM (16 GB) and optional GPU VRAM (6 GB) are never oversubscribed by concurrent model loads.

---

## 6. Device & Environment Strategy (CPU-First)

1. **Default Device = CPU:** On startup, the system checks `torch.cuda.is_available()` only if `AERORESQ_DEVICE=auto` or `cuda` is configured. By default (`AERORESQ_DEVICE=cpu`), it runs safely on CPU-only PyTorch.
2. **Graceful Fallback:** If the user requests `cuda` but PyTorch is CPU-only or VRAM allocation fails, the pipeline logs a clear warning and either falls back to `cpu` or fails cleanly with an actionable message—never crashing the FastAPI server.
3. **Health Check Reporting:** `GET /api/v1/health` reports the active Python version, PyTorch version, CUDA availability, and active device so the developer and user always know how inference is running.
