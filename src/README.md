# AeroResQ AI – AI-Powered Drone-Based Disaster Management System

**Intelligent Aerial Vision for Disaster Detection and Rescue Support**

AeroResQ AI is a software-based disaster management prototype that uses computer vision and deep learning to identify potential human survivors in images and videos captured from drones. It processes uploaded media, detects people, draws bounding boxes, and generates annotated images, videos, and detection metadata.

The project's goal is to support rescue teams by helping them review aerial footage more efficiently.

## 1. Key Features

- **Human Detection:** Detects people using the YOLO11n object detection model.
- **Image Detection:** Upload an image and view detected people with bounding boxes.
- **Video Detection:** Process videos frame by frame and generate annotated videos.
- **Detection Statistics:** View total detections, confidence scores, frame statistics, and maximum detections per frame.
- **Interactive Dashboard:** Monitor backend and AI engine status.
- **Annotated Outputs:** View and download processed images and videos.
- **GPU Acceleration:** Supports NVIDIA CUDA when a compatible GPU environment is available.
- **Modern Web Interface:** Responsive React-based dashboard with a rescue-tech visual theme.

## 2. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Routing | React Router |
| HTTP requests | Axios |
| Icons | Lucide React |
| Backend | Python, FastAPI |
| API validation | Pydantic |
| AI model | YOLO11n |
| Deep learning | PyTorch |
| Computer vision | OpenCV |
| Testing | Pytest |
| GPU acceleration | NVIDIA CUDA |

## 3. System Architecture

```text
              USER
                |
                v
       REACT WEB APPLICATION
          (Frontend)
                |
          Axios Requests
                |
                v
          FASTAPI BACKEND
                |
        Detection Service
                |
                v
       YOLO11n DETECTION ENGINE
                |
          OpenCV Processing
                |
        +-------+-------+
        |               |
        v               v
   IMAGE PIPELINE   VIDEO PIPELINE
        |               |
        +-------+-------+
                |
                v
       ANNOTATED OUTPUTS
                |
                v
       FRONTEND RESULTS
```

## 4. Project Structure

```text
airoresq-ai-disaster-management/
│
├── backend/
│   ├── routes/
│   ├── services/
│   ├── config.py
│   ├── schemas.py
│   └── main.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── context/
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
│
├── src/
│   └── detection/
│       ├── config.py
│       ├── detector.py
│       ├── visualizer.py
│       ├── image_pipeline.py
│       └── video_pipeline.py
│
├── models/
│   └── yolo11n.pt
│
├── tests/
│   ├── test_backend_api.py
│   └── test_detection_engine.py
│
├── scripts/
├── outputs/
├── docs/
├── requirements.txt
└── README.md
```

*Generated outputs, uploaded media, and model weights may be excluded from Git using `.gitignore`.*

## 5. System Requirements

Recommended development environment:

- Windows 10/11
- Python 3.12
- Node.js and npm
- NVIDIA GPU with CUDA-compatible PyTorch for GPU acceleration
- At least 8 GB RAM; 16 GB recommended
- Internet connection for initial dependency and model setup

**Tested development hardware:**
- GPU: NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM)
- RAM: Approximately 16 GB
- Python: 3.12.5
- OpenCV: 5.1.0
- Pytest: 9.2.0

CPU inference may also be possible, depending on the installed PyTorch environment and available resources.

## 6. Installation and Setup

### Step 1: Clone the repository

```powershell
git clone https://github.com/CoderDebajyoti/airoresq-ai-disaster-management.git
cd airoresq-ai-disaster-management
```

### Step 2: Set up the Python environment

```powershell
py -3.12 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install backend and AI dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Ensure the YOLO11n model weights are available at the model path configured by the detection engine. The model weights are not necessarily included in the Git repository.

### Step 3: Install frontend dependencies

Open a second terminal:

```powershell
cd C:\GitHub\airoresq-ai-disaster-management\frontend
npm install
```

## 7. Running the Project

The backend and frontend must run in separate terminals.

### Terminal 1 – Start the backend

```powershell
cd C:\GitHub\airoresq-ai-disaster-management

.\.venv\Scripts\Activate.ps1

python -m uvicorn backend.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### Terminal 2 – Start the frontend

```powershell
cd C:\GitHub\airoresq-ai-disaster-management\frontend

npm run dev
```

Frontend URL:

http://127.0.0.1:5173

The frontend uses `VITE_API_BASE_URL` to configure the backend API base URL. Its development default is `http://127.0.0.1:8000`.

## 8. How to Use AeroResQ AI

1. Start the backend and frontend.
2. Open the frontend in your browser.
3. Check the dashboard for backend and AI engine status.
4. Open Image Detection or Video Detection.
5. Upload a supported image or video.
6. Start the detection process.
7. Review the annotated media and detection statistics.
8. View or download the generated output.

## 9. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check backend and AI status |
| POST | `/api/detect/image` | Upload and process an image |
| POST | `/api/detect/video` | Upload and process a video |
| GET | `/api/outputs/{file_id}` | Retrieve a generated output |
| GET | `/docs` | Interactive Swagger API documentation |

For output downloads, the output endpoint also supports the `download=true` query parameter.

## 10. Testing

Run the automated backend and AI test suite from the project root:

```powershell
python -m pytest -v
```

Latest verified result:

- Backend API tests: 9 passed
- AI detection engine tests: 8 passed
- Total: **17 passed**

Build the frontend for production:

```powershell
cd frontend
npm run build
```

Latest verified result: TypeScript compilation and Vite production build completed successfully.

Note: The production build currently reports a JavaScript bundle-size warning for a chunk larger than 500 kB. This does not prevent the build from succeeding.

## 11. Current Project Limitations

AeroResQ AI is currently a working prototype, not a production-ready emergency response system.

- Current detection scope is human detection.
- Real-world aerial footage accuracy has not yet been comprehensively validated.
- Small or partially occluded people may be missed.
- Detection results depend on video quality, camera angle, lighting, and model confidence.
- The current video pipeline processes uploaded videos rather than providing live drone streaming.
- Person tracking and unique survivor identification are not implemented.
- Building damage detection is not currently implemented.
- Authentication, rate limiting, and production-grade access controls are not implemented.
- Generated outputs require an appropriate storage cleanup strategy.

Detection results should be reviewed by human operators and must not be treated as confirmed survivor counts.

## 12. Future Improvements

- Validate detection performance using appropriately licensed aerial disaster datasets.
- Improve small-person detection and model accuracy.
- Explore person tracking across video frames.
- Add building and infrastructure damage detection.
- Add map-based detection visualization.
- Explore real-time drone video integration.
- Add user authentication and role-based access.
- Improve storage management and production deployment.
- Optimize frontend bundle size through code splitting.

## 13. Team GitHub Workflow

The shared team branch is `main`. Each contributor should work on their own branch.

### Before starting work

Check your current branch:

```bash
git branch --show-current
```

Check your working tree:

```bash
git status
```

Fetch updates:

```bash
git fetch origin
```

After reviewing and safely saving any local changes, synchronize your personal branch:

```bash
git merge origin/main
```

### After completing work

Review changes:

```bash
git status
```

Stage and commit:

```bash
git add .
git commit -m "Describe your changes"
```

Push your personal branch:

```bash
git push origin <your-branch-name>
```

Create a Pull Request on GitHub with:

- Base: `main`
- Compare: your personal branch

Ask teammates to review the changes before merging.

---

## 14. Project Objective

AeroResQ AI demonstrates how artificial intelligence, computer vision, and web technologies can be combined to build a disaster-management support prototype.

By automating human detection in uploaded aerial images and videos, the project aims to make disaster-footage analysis more efficient and provide useful visual information to rescue teams.

**Project:** AeroResQ AI – AI-Powered Drone-Based Disaster Management System

**Repository:** https://github.com/CoderDebajyoti/airoresq-ai-disaster-management
