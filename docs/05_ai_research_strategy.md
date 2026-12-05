# 05. AI Research Strategy — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Hardware Target:** CPU-first (Windows 64-bit, Python 3.12.5, 16 GB RAM); optional NVIDIA RTX 3050 Laptop GPU (6 GB VRAM).

> **Research Integrity Notice:** No model accuracy, mAP, or F1 scores are claimed in Phase 0. All performance figures must be measured empirically on held-out validation splits during the AI research and training phases.

---

## 1. Separation of Pretrained Inference vs. Fine-Tuning

A core architectural principle of AeroResQ is **never conflating general-purpose pretrained weights with domain-specific disaster capabilities**:

| Capability | Pretrained COCO Model (e.g., `yolov8n.pt`) | Fine-Tuned / Domain-Trained Model |
| :--- | :--- | :--- |
| **Aerial Human Detection (Pipeline A)** | Can serve as an initial *baseline* only (often misses small/oblique aerial humans). | Fine-tuned on aerial/drone person datasets (e.g., VisDrone, HERIDAL, SARD) to handle small scale and top-down angles. |
| **Building / Damage Detection (Pipeline B)** | **Cannot** detect structural damage (`building` and damage classes do not exist in COCO-80). | Must be trained/fine-tuned on labeled disaster/building damage datasets before claiming damage severity. |

**Fallback Honesty Rule:** If Pipeline B is run without damage-trained weights, it must either report `severity_supported = false` (`damage_severity = "unclassified"`) or refuse to output severity labels rather than guessing.

---

## 2. Pipeline A: Aerial Human Detection & Tracking

### 2.1 Challenges in Drone-Based Person Detection
- **Tiny Object Scale:** At 30–100 m altitude, a human may occupy only 15×15 to 40×40 pixels.
- **Viewpoint & Pose Variation:** Top-down (nadir) and oblique angles distort typical upright human silhouettes; survivors may be lying down, partially occluded by debris, foliage, or water.
- **Motion Blur & Compression:** Video compression artifacts and drone movement reduce edge clarity.

### 2.2 Candidate Datasets for Pipeline A

| Dataset | Viewpoint & Domain | Primary Use | Licensing & Accessibility |
| :--- | :--- | :--- | :--- |
| **VisDrone (VisDrone-DET / VID)** | Urban/suburban drone imagery and video; includes `pedestrian` and `people` classes. | General aerial person detection and video tracking. | Publicly available for academic/non-commercial research via official repo/mirrors; requires adherence to academic license terms. |
| **HERIDAL** | High-resolution UAV search-and-rescue images in Mediterranean wilderness/mountain terrain. | Detecting small, camouflaged/partially occluded humans in SAR scenarios. | Academic research dataset; available from University of Split (check dataset terms for non-commercial use). |
| **SARD (Search and Rescue Dataset)** | Drone-captured human poses (standing, lying, sitting) in search-and-rescue contexts. | Fine-tuning for disaster survivor postures rather than normal walking pedestrians. | Publicly shared for research (typically via academic/Roboflow/official links; verify license before redistribution). |
| **Okutama-Action / SeaDronesSee** | Aerial human action (Okutama) and maritime SAR (SeaDronesSee). | Supplementary aerial person/water-rescue evaluation. | Academic/research licenses; registration often required for SeaDronesSee. |

### 2.3 Recommended Models & Tracking (6 GB VRAM Compatible)
- **Detector:** `YOLOv8n` or `YOLO11n` (nano) as the CPU-friendly default; `YOLOv8s` / `YOLO11s` (small) when optional 6 GB CUDA GPU is available.
- **Small-Object Strategy:** Use `640×640` or `960×960` input resolution with **SAHI (Slicing Aided Hyper Inference)** or tiled inference on high-resolution static images during evaluation, keeping batch size = 1 to stay within 6 GB VRAM.
- **Cross-Frame Tracking:** Lightweight **ByteTrack** or **BoT-SORT** (built into Ultralytics/OpenCV workflows, or a pure-Python IoU + Kalman filter tracker) on sampled frames so consecutive detections of the same survivor share a `track_id`.

---

## 3. Pipeline B: Infrastructure & Building Damage Detection

### 3.1 Candidate Datasets for Pipeline B

| Dataset | Modality & Viewpoint | Labels & Granularity | Licensing & Accessibility |
| :--- | :--- | :--- | :--- |
| **xBD (xView2)** | High-resolution **satellite** imagery (pre- and post-disaster pairs across 19 disasters). | Building polygons + 4-level damage scale (`no-damage`, `minor-damage`, `major-damage`, `destroyed`). | Open for non-commercial / research use (CC BY-NC-SA 4.0 / xView2 challenge terms; requires registration on xview2.org). |
| **RescueNet** | High-resolution **UAV (drone)** post-hurricane imagery (Hurricane Michael). | Pixel-level semantic segmentation for buildings (`No Damage`, `Medium Damage`, `Major Damage`, `Total Destruction`), roads, trees, water. | Publicly available for academic research (verify exact license on official GitHub/paper page). |
| **FloodNet** | Low-altitude **UAV** post-flood imagery (Hurricane Harvey). | Semantic segmentation + VQA for flooded vs. non-flooded buildings and roads. | Publicly available for academic/research use. |
| **ISBDA (Instance Segmentation in Building Damage Assessment)** | **UAV / aerial** post-tornado & hurricane imagery. | Bounding boxes/masks with damage severity levels. | Academic research access via authors/repository. |

### 3.2 Satellite-to-Drone Domain Differences (Why xBD Alone Is Not Enough)
While **xBD** is the gold-standard large-scale building damage benchmark, it consists of **nadir satellite** imagery, whereas AeroResQ targets **low-altitude drone** footage. Key domain gaps include:
1. **Perspective:** Satellites are strictly top-down (roofs only); drones frequently fly at oblique angles, showing walls, facades, and lateral collapse.
2. **Ground Sampling Distance (GSD):** Satellite imagery is ~0.3–0.8 m/pixel; drone imagery is ~0.01–0.05 m/pixel (10×–50× sharper, revealing cracks, rubble texture, and partial roof damage).
3. **Pre/Post Pair Availability:** xBD relies heavily on *bi-temporal* (pre-disaster + post-disaster) image pairs. In real disaster drone flights, pre-disaster drone footage of the exact same angle rarely exists—requiring **single-image (post-disaster only)** inference.

**Recommended Strategy for AeroResQ:**
- Use **RescueNet / FloodNet** (converted from masks to bounding boxes if using YOLO) as the primary **drone-domain** dataset, and optionally **xBD** (post-disaster tiles only) for pretraining or cross-domain experimentation—explicitly documenting any domain gap in the evaluation report.

### 3.3 Recommended Models for Pipeline B (6 GB VRAM Compatible)
- **Option 1 (Single-Stage Detector):** `YOLOv8n` / `YOLOv8s` trained on converted bounding boxes with classes (`building_no_damage`, `building_minor_damage`, `building_major_damage`, `building_destroyed`).
- **Option 2 (Two-Stage Modular):** Stage 1 detects building/structure bounding boxes; Stage 2 runs a lightweight image classifier (`MobileNetV3-Small` or `EfficientNet-B0`) on cropped building patches to classify damage severity. This keeps each model tiny (<20 MB) and very easy to train within 6 GB VRAM.

---

## 4. Training & Hardware Feasibility (6 GB VRAM / 16 GB RAM)

To train or fine-tune models safely on an RTX 3050 Laptop (6 GB VRAM) without OOM crashes:
- **Image Size (`imgsz`):** `640` (avoid `1280` during training).
- **Batch Size:** `4` or `8` with gradient accumulation if needed.
- **Mixed Precision (`amp=True` / FP16):** Halves VRAM usage during CUDA training.
- **Workers:** Set `workers=2` on Windows to avoid multiprocessing RAM spikes inside 16 GB system memory.
- **CPU-Only Fallback:** All *inference* paths must be benchmarked on CPU first; training should be run only when CUDA is verified or via external academic compute (e.g., Google Colab / Kaggle) with exported `.pt` / `.onnx` weights loaded locally.

---

## 5. Evaluation Metrics

All experiments in later phases must report standardized metrics:
- **Object Detection (Pipelines A & B):** `Precision`, `Recall`, `F1-Score`, `mAP@0.5`, and `mAP@0.5:0.95`.
- **Damage Severity Classification (Pipeline B):** `Macro-F1` (critical because `destroyed` and `minor_damage` classes are often heavily imbalanced) and a normalized **Confusion Matrix**.
- **Tracking (Pipeline A):** `MOTA` (Multiple Object Tracking Accuracy) or `IDF1` / ID-switch count on sampled video clips.
- **Runtime Efficiency:** Average inference latency (ms/frame) and peak RAM/VRAM usage on both `cpu` and `cuda:0`.
