# AeroResQ — AI-Powered Drone-Based Disaster Management System

**Intelligent Aerial Vision for Disaster Detection and Rescue Support**  
*B.Tech Computer Science and Engineering Final-Year Project*

> **Current Status:** **Phase 1 Complete (Backend Foundation, Database & Mission API).** See [Phase 1 Report](docs/phase1_backend_report.md) for verification details.

---

## 1. Project Overview

**AeroResQ** is a modular, research-oriented software prototype designed to analyze existing aerial drone imagery and video captured during disasters. It assists human operators by:
1. Flagging **potential human survivors** for human-in-the-loop verification (**Pipeline A**).
2. Identifying **buildings and structural damage** where supported by a labeled dataset and trained model (**Pipeline B**).
3. Associating detections with **geographical coordinates** when verified EXIF GPS, telemetry logs, or mission coordinates are available—while remaining transparent when location data is missing.

AeroResQ is a **CPU-first** software prototype with optional, independently verified GPU support. It does not involve physical drone hardware.

---

## 2. Backend Quick Start (Phase 1)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.db.init_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

See [backend/README.md](backend/README.md) for full setup, Swagger UI (`/docs`), and testing instructions.

---

## 3. Proposed System Architecture

```mermaid
flowchart TB
    Frontend["React + Vite + TypeScript + Tailwind + Recharts + Leaflet"] -->|REST JSON / Multipart| Backend["FastAPI + Pydantic + SQLAlchemy (SQLite)"]
    Backend -->|FFmpeg + OpenCV| Storage["Local Media & Sampled Frames"]
    Backend -->|Sequential Job Queue| PipeA["Pipeline A: Human Detection & Tracking"]
    Backend -->|Sequential Job Queue| PipeB["Pipeline B: Infrastructure Damage Detection"]
    PipeA -->|Read Frames| Storage
    PipeB -->|Read Frames| Storage
```

---

## 4. Documentation Index

1. [01. Project Requirements](docs/01_project_requirements.md)
2. [02. System Architecture](docs/02_system_architecture.md)
3. [03. Database Design](docs/03_database_design.md)
4. [04. API Specification](docs/04_api_specification.md)
5. [05. AI Research Strategy](docs/05_ai_research_strategy.md)
6. [06. Mapping Strategy](docs/06_mapping_strategy.md)
7. [07. Development Roadmap](docs/07_development_roadmap.md)
8. [08. Risk Analysis](docs/08_risk_analysis.md)
9. [Phase 1 Backend Report](docs/phase1_backend_report.md)
