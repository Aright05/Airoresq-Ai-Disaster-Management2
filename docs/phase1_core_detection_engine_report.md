# AeroResQ AI — Phase 1: Core Human Detection Engine Report

## 1. Environment Configuration

- **Operating System:** Windows 11
- **Virtual Environment:** Project-local `.venv` created with Python `3.12.5` (`C:\Users\ariji\AppData\Local\Programs\Python\Python312\python.exe`)
- **PyTorch Wheel Index:** `https://download.pytorch.org/whl/cu126`
- **Ultralytics Config Path:** Set via `YOLO_CONFIG_DIR` to the user temp directory (`%TEMP%\Ultralytics`) in `src/detection/detector.py` and `scripts/verify_environment.py` to avoid permission conflicts on `AppData\Roaming\Ultralytics`.

---

## 2. Installed Library Versions

Recorded in [requirements.txt](file:///c:/GitHub/airoresq-ai-disaster-management/requirements.txt):

| Package | Version |
|---|---|
| `torch` | `2.14.1+cu126` |
| `torchvision` | `0.29.1+cu126` |
| `ultralytics` | `8.4.229` |
| `opencv-python` | `5.1.0.95` |
| `opencv-python-headless` | `5.1.0.95` |
| `numpy` | `2.5.4` |
| `pillow` | `13.0.0` |
| `pytest` | `9.2.0` |

---

## 3. CUDA and GPU Verification

Verified via `.\.venv\Scripts\python.exe scripts/verify_environment.py`:

- **Python:** `3.12.5`
- **PyTorch:** `2.14.1+cu126`
- **CUDA Available:** `True`
- **CUDA Version:** `12.6`
- **GPU Device Name:** `NVIDIA GeForce RTX 3050 6GB Laptop GPU`
- **GPU Inference Test:** Passed on `cuda:0` with `models/yolo11n.pt`.

---

## 4. YOLO Model Details

- **Model:** Pretrained `yolo11n.pt` (downloaded to gitignored `models/yolo11n.pt`, 5.4 MB)
- **Class Filter:** COCO class ID `0` (`person`) only
- **Default Confidence Threshold:** `0.25` (configurable via `DetectionConfig.confidence_threshold` and CLI `--conf`)
- **Training / Fine-tuning:** None (pretrained weights only, per Phase 1 scope)

---

## 5. Implemented Files

### Core Detection Package (`src/detection/`)
- [src/__init__.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/__init__.py) — Package marker.
- [src/detection/__init__.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/__init__.py) — Public package exports.
- [src/detection/config.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/config.py) — `DetectionConfig`, default model path, supported extensions, and person class constants.
- [src/detection/detector.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/detector.py) — `Detection`, `resolve_device`, and `HumanDetector` (GPU selection, person-only filtering, confidence & `bbox_xyxy` extraction).
- [src/detection/visualizer.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/visualizer.py) — `draw_detections` (colored bounding boxes, `person <conf>` labels, and top-left HUD with human count and optional frame/timestamp).
- [src/detection/image_pipeline.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/image_pipeline.py) — `validate_image_path` and `process_image` (validation, inference, counting, annotated image export, JSON export).
- [src/detection/video_pipeline.py](file:///c:/GitHub/airoresq-ai-disaster-management/src/detection/video_pipeline.py) — `validate_video_path` and `process_video` (streaming frame-by-frame inference, per-frame counts, timestamps, annotated MP4 export, JSON export).

### CLI Scripts (`scripts/`)
- [scripts/verify_environment.py](file:///c:/GitHub/airoresq-ai-disaster-management/scripts/verify_environment.py) — Environment, CUDA, and GPU inference verification.
- [scripts/detect_image.py](file:///c:/GitHub/airoresq-ai-disaster-management/scripts/detect_image.py) — Single-image CLI inference.
- [scripts/detect_video.py](file:///c:/GitHub/airoresq-ai-disaster-management/scripts/detect_video.py) — Frame-by-frame video CLI inference.

### Tests & Configuration
- [tests/test_detection_engine.py](file:///c:/GitHub/airoresq-ai-disaster-management/tests/test_detection_engine.py) — Automated `pytest` suite (8 tests).
- [requirements.txt](file:///c:/GitHub/airoresq-ai-disaster-management/requirements.txt) — Pinned `.venv` dependencies.
- [.gitignore](file:///c:/GitHub/airoresq-ai-disaster-management/.gitignore) — Excludes `.venv/`, `__pycache__/`, `*.pyc`, `*.pt`, `models/`, `uploads/`, `outputs/`, `*.tmp`, `temp/`, `tmp/`, `.pytest_cache/`.

---

## 6. Test Results

Command: `.\.venv\Scripts\python.exe -m pytest -v`

- **Result:** **8 passed in 5.76s** (`0` failed, `0` skipped)
  - `test_model_loading` — PASSED
  - `test_missing_model_raises` — PASSED
  - `test_person_class_filtering_and_bbox_validity` — PASSED
  - `test_draw_detections_and_counting` — PASSED
  - `test_image_pipeline_end_to_end` — PASSED
  - `test_video_pipeline_end_to_end` — PASSED
  - `test_invalid_image_handling` — PASSED
  - `test_invalid_video_handling` — PASSED

---

## 7. Image Detection Results

1. **Repo Illustration (`img/aerial_human_detection.png`):**
   - Device: `cuda:0`
   - Detected humans: `0` (expected, as this asset is an illustrative diagram rather than a real photograph).
   - Annotated output saved to `outputs/sample_image_detected.jpg` and JSON to `outputs/sample_image_detections.json`.

2. **Real Photograph (`ultralytics/assets/bus.jpg`):**
   - Device: `cuda:0`
   - Image dimensions: `810x1080`
   - Detected humans: `4`
   - Confidences: `0.8881`, `0.8783`, `0.8558`, `0.6219` (all `class_name: "person"`)
   - Annotated output saved to `outputs/bus_detected.jpg` and JSON to `outputs/bus_detections.json`.

---

## 8. Video Detection Results

1. **Synthetic 10-Frame Clip (`outputs/sample_input.mp4` from `img/aerial_human_detection.png`):**
   - Device: `cuda:0`
   - Frames processed: `10` at `10.0 FPS`
   - Total detections: `0`, Max in frame: `0`
   - Output video: `outputs/sample_video_detected.mp4` (`723,919` bytes, verified readable with `cv2.VideoCapture`).

2. **10-Frame Clip from Real Photograph (`outputs/bus_input.mp4` from `bus.jpg`):**
   - Device: `cuda:0`
   - Frames processed: `10` at `10.0 FPS`
   - Total detections: `40`, Max in frame: `4`
   - Output video: `outputs/bus_video_detected.mp4` and JSON `outputs/bus_video_detections.json`.

---

## 9. Known Limitations

- **Pretrained COCO Weights Only:** `yolo11n.pt` is trained on COCO ground-level imagery; high-altitude/top-down drone perspectives with very small humans may have lower recall until fine-tuned on aerial datasets (e.g., VisDrone) in later milestones.
- **No Tracking Yet:** Video detection operates frame-by-frame without tracking IDs (per Phase 1 scope).
- **OpenH264 Notice on Windows:** OpenCV's FFmpeg backend logs a `Failed to load OpenH264 library: openh264-2.7.0-win64.dll` warning when probing `avc1` before falling back to an available backend/codec. Output MP4 files are still written and readable, though browser playback compatibility should be verified in Phase 2/3.

---

## 10. Exact Commands to Run the Project

```powershell
# 1. Verify environment and GPU inference
.\.venv\Scripts\python.exe scripts/verify_environment.py

# 2. Run automated tests
.\.venv\Scripts\python.exe -m pytest -v

# 3. Run image detection
.\.venv\Scripts\python.exe scripts/detect_image.py <path-to-image> --conf 0.25

# 4. Run video detection
.\.venv\Scripts\python.exe scripts/detect_video.py <path-to-video> --conf 0.25
```
