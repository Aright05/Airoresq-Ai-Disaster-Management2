# Phase 3.0 — AI Environment and Research Audit (AeroResQ)

**Audit Type:** Strictly Read-Only Inspection, Compatibility Research & Architecture Planning  
**Target Hardware:** Windows 64-bit, Python 3.12.5, NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM), Driver 581.95 (driver-reported CUDA 13.0), 15.69 GB System RAM (~3.04 GB free at audit time)  
**Labels Used:** `VERIFIED` | `PARTIALLY VERIFIED` | `NOT VERIFIED` | `NOT RECOMMENDED`

---

## 1. Executive Summary

AeroResQ's Phase 1–2.1 backend is verified and healthy: Python `3.12.5`, SQLAlchemy `2.0.58`, `pip check` reporting **no broken requirements**, **49 automated tests passing**, and successful backend imports. PyTorch is **not installed** in `backend/.venv/`.

To protect the working backend from dependency or RAM destabilization, **AI dependencies must be installed in a separate environment (`ai_env/`)**, leaving `backend/.venv/` unchanged. For the 6 GB VRAM / ~3.04 GB free RAM ceiling, only **small models (`imgsz=640`, `batch_size=1`)** with sequential model loading/unloading are recommended. Pipeline A (human candidate detection) and Pipeline B (infrastructure damage analysis) must remain strictly decoupled, with mandatory human verification and `severity_supported=false` unless a model genuinely supports damage severity.

**Key Verdict:** `PARTIALLY VERIFIED` — Backend is healthy and ready; proceed to **Phase 3.1** using a separate `ai_env/` and verified dataset/framework licenses.

---

## 2. Existing Architecture Inspection (Audit Task A)

### 2.1 Inspected Components
- **Entry & Config:** `backend/app/main.py`, `backend/app/core/config.py`, `backend/requirements.txt`
- **Database & Models:** `backend/app/db/base.py`, `session.py`, `init_db.py`, `models/{mission,media,processing_job,detection_location,human_detection,damage_detection,report}.py`
- **Routes & Services:** `api/routes/{health,missions,media,frames,telemetry}.py`, `services/{exif,file_validation,frame_extraction,geolocation,media,metadata,telemetry}_service.py`, `utils/{ffmpeg_utils,file_storage}.py`
- **Tests:** All 11 test files under `backend/tests/` (49 tests)

### 2.2 Findings
| Check | Status | Details |
| :--- | :--- | :--- |
| **Backend Environment Health** | `VERIFIED` | Python `3.12.5`, SQLAlchemy `2.0.58`, `pip check` reports no broken requirements, 49 tests pass, backend imports cleanly. (Historical `cp314` wheel issues from earlier setup are resolved.) |
| **Existing AI implementations** | `VERIFIED` | None implemented yet. `health.py` safely probes optional `torch` via `importlib.import_module("torch")` and returns `pytorch_version: null`, `cuda_available: false`, `active_device: "cpu"`. |
| **Placeholders / unfinished modules** | `VERIFIED` | `api/routes/jobs.py`, `api/routes/detections.py`, `api/routes/reports.py`, and `ai_pipelines/` do not exist yet. |
| **Detection DB schemas** | `VERIFIED` | `HumanDetection` stores `job_id`, `media_id`, `location_id`, `frame_index`, `timestamp_seconds`, `track_id`, `bbox_x1..y2`, `confidence`, `verification_status`, `operator_notes`. `DamageDetection` stores `structure_label`, `damage_severity`, `severity_supported` (`bool`), `bbox_x1..y2`, `confidence`, `verification_status`, `operator_notes`. |
| **Model version & inference metadata** | `PARTIALLY VERIFIED` | `ProcessingJob` stores `model_name`, `device_used`, `confidence_threshold`, `sample_fps`, `started_at`, `completed_at`, `error_message`—sufficient for independent pipelines, but lacks dedicated `model_version` and `inference_metadata_json` columns (can be encoded in `model_name` or added via safe additive migration in Phase 3). |
| **Independent pipeline support** | `VERIFIED` | `ProcessingJob.pipeline_type` (`human_detection` vs `damage_detection`) and separate `human_detections` / `damage_detections` tables support independent execution. |
| **Environment isolation need** | `VERIFIED` | `backend/.venv/` must remain unchanged; installing PyTorch/Ultralytics into a separate `ai_env/` avoids destabilizing the verified OpenCV `4.14.0` + NumPy `2.5.5` + FastAPI backend. |

---

## 3. Hardware Constraints & GPU/Memory Strategy (Audit Task C)

- **Confirmed Profile:** Windows 64-bit, Python `3.12.5`, RTX 3050 Laptop (`6 GB VRAM`), Driver `581.95` (driver-reported CUDA `13.0`), `15.69 GB` RAM (`~3.04 GB` free at audit time), OpenCV `4.14.0`, NumPy `2.5.5`, PyTorch not installed.
- **CUDA Note:** Driver-reported CUDA `13.0` indicates only the maximum CUDA version supported by the NVIDIA driver—it does **not** prove that CUDA Toolkit or CUDA-enabled PyTorch is installed (`NOT VERIFIED`). In Phase 3.1, select the official Windows/Python 3.12-compatible PyTorch build from `https://pytorch.org/get-started/locally/` inside `ai_env/` and test actual GPU execution (`torch.cuda.is_available()` and a small tensor test) rather than assuming CUDA works.

### Recommended Strategy for 6 GB VRAM & ~3 GB Free RAM
1. **Small Pretrained/Fine-Tuned Models Only:** Use nano/small architectures (`YOLOv8n`/`YOLO11n` or `YOLOv8s`, `MobileNetV3-Small`/`EfficientNet-B0`). `NOT RECOMMENDED`: `YOLOv8l/x` or large ViT/DETR models.
2. **Conservative Inference Resolution & Batching:** `imgsz=640`, **`batch_size=1`** initially.
3. **Streaming Frame Inference:** Read extracted frame JPEGs one-by-one from disk; never preload all video frames into RAM.
4. **Sequential Model Loading & Unloading:** Never load Pipeline A and Pipeline B models simultaneously. Load one model per job, run inference, `del model`, `gc.collect()`, and `torch.cuda.empty_cache()` (when CUDA is active).
5. **CPU-First + Optional CUDA Fallback:** Default `device="cpu"`. Catch `torch.cuda.OutOfMemoryError` / OOM `RuntimeError`, clear cache, and fall back or fail cleanly with an explicit `error_message`.
6. **VRAM/RAM Monitoring:** Log `torch.cuda.memory_allocated()` / `max_memory_allocated()` when CUDA is active.

---

## 4. Library Compatibility Matrix (Audit Task B)

| Library | Recommended Range | Py 3.12 | Windows | CUDA / CPU | Environment Placement & Notes | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PyTorch** | Latest stable `2.x` (official Windows `cp312` build) | Yes | Yes | CPU or official CUDA wheel | **`ai_env/`** — Select exact build via `https://pytorch.org/get-started/locally/`; do not assume CUDA without runtime test. | `VERIFIED` |
| **TorchVision** | Paired with PyTorch release | Yes | Yes | Matches PyTorch | **`ai_env/`** — Must match exact PyTorch build. | `VERIFIED` |
| **Ultralytics** | Latest `8.3.x+` | Yes | Yes | Uses PyTorch CPU/CUDA | **`ai_env/`** — Supports NumPy `>=2.0`. **AGPL-3.0** license (`https://www.ultralytics.com/license`). Exporting to ONNX does **not** automatically remove framework/weight license obligations. Avoid installing `opencv-python` alongside `opencv-python-headless`. | `VERIFIED` |
| **OpenCV** | `opencv-python-headless >=4.10,<5` (installed: `4.14.0`) | Yes | Yes | CPU | **`backend/.venv/`** (keep unchanged). Never install `opencv-python` and `opencv-python-headless` together. | `VERIFIED` |
| **NumPy** | `>=2.0,<3` (installed: `2.5.5`) | Yes | Yes | CPU | **`backend/.venv/`** & **`ai_env/`** — Compatible with modern Ultralytics, ONNX Runtime `>=1.19`, scikit-learn `>=1.4.2`. | `VERIFIED` |
| **ONNX Runtime** | `onnxruntime >=1.19.0` / `onnxruntime-gpu >=1.19.0` | Yes | Yes | CPU or CUDA 12.x | **`ai_env/`** (or future lightweight inference). | `VERIFIED` |
| **scikit-learn** | `>=1.4.2` | Yes | Yes | CPU | **`ai_env/`** — Used for evaluation metrics and confusion matrices. | `VERIFIED` |

---

## 5. Human Detection Model & Dataset Comparison (Audit Task D)

> **Critical Semantic Rule:** Aerial person detection **must** label outputs as **potential human/person detections requiring human operator verification**—never as confirmed survivors autonomously.

| Dataset | Perspective & Scale | Small/Occluded Humans | Annotation Quality & Classes | Availability & Suitability | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VisDrone** (`VisDrone-DET`/`VID`) | Urban/suburban drone oblique & nadir views | Very small pedestrians, dense scenes | Bounding boxes (`pedestrian`, `people`, vehicles) | Publicly downloadable via GitHub; **strong primary candidate** for Pipeline A. | `VERIFIED` |
| **UAVDT** | Urban UAV video (traffic/surveillance) | Small targets, mostly vehicles | Bounding boxes (vehicle-focused) | Public via Zenodo/mirrors; **weak for human detection** (`NOT RECOMMENDED` as primary human dataset). | `PARTIALLY VERIFIED` |
| **Okutama-Action** | Aerial UAV video at 45°–90° | Small/medium humans performing actions | Bounding boxes + action labels (standing, sitting, lying) | Public via `okutama-action.org`; useful for **diverse survivor postures**. | `VERIFIED` |
| **HERIDAL / SARD** | Wilderness/SAR UAV imagery | Very small, camouflaged/lying humans | Bounding boxes (`person`) | Academic access; **high relevance to disaster SAR**, verify per-dataset terms before use. | `PARTIALLY VERIFIED` |

- **Model Choice:** `YOLOv8n` / `YOLO11n` (COCO-pretrained weights as initial baseline only; fine-tuning on VisDrone + Okutama-Action required for small aerial human recall). Optional tracking via ByteTrack/IoU-Kalman on sampled frames.

---

## 6. Infrastructure Damage Model & Dataset Comparison (Audit Task E)

> **Critical Technical Rule:** Generic COCO-pretrained object detectors **cannot** determine structural building damage severity. Severity labels must only be emitted when `severity_supported=True` from a damage-trained model; otherwise `severity_supported=False` and `damage_severity="unclassified"`.

### 6.1 Dataset Comparison
| Dataset | Modality & Viewpoint | Annotations & Classes | Drone vs. Satellite Domain Gap | Suitability | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **xBD / xView2** | High-res **satellite** (nadir) | Building polygons + 4 damage levels (`no-damage`, `minor-damage`, `major-damage`, `destroyed`); requires **pre+post** pairs | **Large gap:** nadir roofs only, coarser GSD (~0.3–0.8 m/px), bi-temporal pairs rarely exist in drone SAR. | Pretraining/cross-domain study only; `NOT RECOMMENDED` alone for oblique drone inference. | `VERIFIED` |
| **RescueNet** | High-res **UAV (drone)** post-Hurricane Michael | **Semantic segmentation** pixel masks: buildings (`No`, `Medium`, `Major`, `Total Destruction`), roads, water | **Minimal gap:** genuine post-disaster UAV imagery, single-image (post-only). | **Strongest primary candidate** for Pipeline B (see Section 6.2 for task trade-offs). | `VERIFIED` |
| **AIDER** | **Aerial/UAV** disaster scenes | **Image-level** event labels (`fire`, `flood`, `collapsed_building`, `traffic_accident`, `normal`) | Drone/aerial viewpoint, **no bounding boxes or per-building severity levels**. | Scene-level triage only (`NOT RECOMMENDED` for per-building bbox severity). | `VERIFIED` |

### 6.2 RescueNet Task Suitability & Trade-Offs
RescueNet natively provides **pixel-level semantic segmentation** masks, whereas AeroResQ's `DamageDetection` schema stores **bounding boxes** (`bbox_x1..y2`), `structure_label`, and `damage_severity`. Three approaches exist:
1. **Semantic Segmentation Approach:** Train a lightweight segmentation model (e.g., UNet/DeepLabV3-MobileNet) directly on RescueNet masks and derive bounding boxes/polygons in post-processing. *Trade-off:* Preserves exact pixel-level rubble/roof boundaries, but requires extra mask-to-bbox post-processing and higher compute.
2. **Converting Segmentation Masks into Bounding Boxes:** Extract connected components from RescueNet masks to generate YOLO bounding-box labels. *Trade-off:* Fast single-stage YOLO inference, **but converted bounding-box labels are NOT equivalent to original segmentation annotations**—adjacent damaged buildings can merge into one box, oblique facades are approximated by axis-aligned boxes, and fine-grained pixel damage ratios are lost.
3. **Two-Stage Building Detection + Damage Classification:** Stage 1 detects building bounding boxes; Stage 2 classifies cropped building patches with a lightweight classifier (`MobileNetV3-Small` / `EfficientNet-B0`). *Trade-off:* Modular and easy to train within 6 GB VRAM, but depends on Stage 1 localization quality and loses surrounding context if crops are tight.

---

## 7. Licensing and Provenance Table (Audit Task F)

> **Legal Disclaimer:** Academic open-source use and closed-source commercial deployment are distinct licensing situations. Any legal interpretation requiring professional review is marked `NOT VERIFIED`. Do **not** assume unrestricted commercial use based on a third-party mirror's license.

### 7.1 Frameworks & Models
| Asset | Official Source | Code License | Model / Weight License | Commercial & Redistribution Notes | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Ultralytics YOLO** | `https://www.ultralytics.com/license` | **AGPL-3.0** (or Enterprise License) | **AGPL-3.0** (weights inherit AGPL-3.0 unless Enterprise License purchased) | Exporting a model to ONNX does **not** automatically eliminate licensing obligations of the original framework or weights. Closed-source/commercial use requires Enterprise License; formal legal review `NOT VERIFIED`. | `VERIFIED` |
| **PyTorch / TorchVision** | `https://pytorch.org/` | **BSD-3-Clause** | N/A (framework) | Permissive; retain copyright notice. | `VERIFIED` |
| **ONNX Runtime** | `https://onnxruntime.ai/` | **MIT** | N/A (runtime) | Permissive; retain copyright notice. | `VERIFIED` |

### 7.2 Datasets
| Dataset | Official Source | Official Dataset License | Code License | Model License | Mirror / Third-Party Hosting Terms | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VisDrone** | `github.com/VisDrone/VisDrone-Dataset` | **CC BY-NC-SA 3.0** (non-commercial) | Repo toolkit terms vary (`NOT VERIFIED` per script) | N/A | HuggingFace/Roboflow mirrors do not override official NC-SA terms | `VERIFIED` (dataset) |
| **Okutama-Action** | `okutama-action.org` | **CC BY-NC-SA 3.0** (non-commercial; commercial requires lab permission) | Repo code (`NOT VERIFIED`) | N/A | N/A | `VERIFIED` (dataset) |
| **UAVDT** | Original Shenzhen Univ. release | `NOT VERIFIED` (original release terms not confirmed) | Community toolkits vary | N/A | Zenodo/Roboflow mirrors list **CC BY 4.0** (do not assume unrestricted commercial use from mirrors) | `NOT VERIFIED` |
| **xBD / xView2** | `xview2.org` | **CC BY-NC-SA 4.0** (requires portal registration) | **BSD-3-Clause** (`xView2_baseline`) | Baseline weights subject to challenge terms (`NOT VERIFIED`) | EOTDL/HuggingFace mirrors require respecting xView2 NC-SA terms | `VERIFIED` (dataset & baseline code) |
| **RescueNet** | `github.com/BinaLab/RescueNet-...` | **CC BY-NC-ND 4.0** (non-commercial, no derivatives) | Repo code license (`NOT VERIFIED` if unspecified) | Pretrained weights (`NOT VERIFIED`) | Check official BinaLab release terms before redistributing derived boxes | `VERIFIED` (dataset) |
| **AIDER** | `github.com/ckyrkou/AIDER` | `NOT VERIFIED` (verify Zenodo record terms directly) | **GPL-3.0** | `NOT VERIFIED` | Hosted via Zenodo; verify Zenodo metadata before use | `NOT VERIFIED` (dataset) |

---

## 8. Recommended Two-Pipeline Architecture (Audit Task G)

Keep **Pipeline A** and **Pipeline B** strictly decoupled behind a shared inference interface (`ai_pipelines/base.py`), with separate configs, weights, label maps, and evaluation reports:
- **Pipeline A (Human Detection):** `Aerial Image/Video` → `Preprocess (640)` → `Human Detector` → `Optional Tracker` → `GPS Association` → `Human Verification (mandatory)` → `DB (human_detections)`
- **Pipeline B (Infrastructure Damage):** `Aerial Image/Video` → `Preprocess (640)` → `Trained Damage Model` → `Damage Classification (severity_supported flag)` → `GPS Association` → `Human Verification (mandatory)` → `DB (damage_detections)`

---

## 9. Evaluation Strategy (Audit Task H)

1. **Leakage Prevention:** Split by **video sequence / flight mission / geographic scene** (never random frame splits). Keep an independently held-out test set untouched until final evaluation.
2. **Detection Metrics:** `Precision`, `Recall`, `F1-Score`, `mAP@0.5`, `mAP@0.5:0.95`, and per-class AP.
3. **Classification Metrics (Damage Severity):** Per-class Precision/Recall/F1, **Macro-F1**, and normalized **Confusion Matrix**.
4. **Runtime Benchmarks:** Mean inference latency (`ms/frame`), peak RAM/VRAM, and **CPU vs. GPU** comparison on the held-out test set.

---

## 10. Risks and Unresolved Questions

1. **~3.04 GB Free RAM Ceiling:** Requires sequential single-model loading and isolating `ai_env/` from `backend/.venv/`.
2. **Ultralytics AGPL-3.0 / Dataset NC Licenses:** Suitable for open-source academic B.Tech research with attribution; commercial deployment is restricted and legal review is `NOT VERIFIED`.
3. **PyTorch CUDA Runtime:** Driver-reported CUDA `13.0` does not guarantee PyTorch CUDA works until tested in `ai_env/`.
4. **RescueNet Mask-to-BBox Loss:** Converting segmentation masks to bounding boxes loses pixel-level nuance.

---

## 11. Recommended Implementation Sequence

1. **Phase 3.1 — Separate AI Environment & Shared Inference Interface:** Create `ai_env/` (keeping `backend/.venv/` untouched), select official PyTorch build from `pytorch.org/get-started/locally/`, verify CPU and actual GPU execution, define shared `ai_pipelines/base.py` interface, and keep `severity_supported=false` unless a model genuinely supports severity.
2. **Phase 3.2 — Human Detection Baseline & Evaluation:** Run COCO baseline vs. VisDrone/Okutama fine-tuned `YOLOv8n`/`YOLO11n`, evaluate on held-out aerial test set, enforce mandatory human verification (`verification_status='unreviewed'`).
3. **Phase 3.3 — Damage-Analysis Baseline & Evaluation:** Evaluate RescueNet task approach (segmentation vs. bbox conversion vs. two-stage crop classifier), keep `severity_supported=false` for non-damage-trained models, and report Macro-F1 + confusion matrix.
4. **Phase 3.4 — Independent Evaluation, Model Card & Integration:** Finalize independent CPU/GPU benchmarks, document model cards (limitations, licenses, metrics), and wire `ProcessingJob` + detection routes into the backend.

---

## 12. Official Reference Links

- PyTorch Local Install Matrix: `https://pytorch.org/get-started/locally/`
- Ultralytics Licensing: `https://www.ultralytics.com/license`
- ONNX Runtime: `https://onnxruntime.ai/`
- scikit-learn: `https://scikit-learn.org/`
- VisDrone: `https://github.com/VisDrone/VisDrone-Dataset`
- Okutama-Action: `https://okutama-action.org/`
- xBD / xView2: `https://xview2.org/`
- RescueNet: `https://github.com/BinaLab/RescueNet-A-High-Resolution-Post-Disaster-UAV-Dataset-for-Semantic-Segmentation`
- AIDER: `https://github.com/ckyrkou/AIDER`

---

## 13. Final Recommendation & Readiness Verdict

**Verdict: `PARTIALLY VERIFIED` — Backend is healthy and verified; proceed to Phase 3.1 with `ai_env/` isolation.**  
Keep `backend/.venv/` untouched, build `ai_env/` for AI research/training, verify PyTorch GPU execution empirically, and enforce human verification + `severity_supported` honesty across both pipelines.

---

## 14. Revision History

- **Rev 1.1 (2026-12-04):** Applied 7 audit corrections:
  1. Updated backend environment status to verified Python `3.12.5`, SQLAlchemy `2.0.58`, clean `pip check`, 49 passing tests, and removed historical `cp314` mismatch claims.
  2. Explicitly recommended separate `ai_env/` while preserving `backend/.venv/` unchanged.
  3. Clarified Ultralytics `AGPL-3.0` obligations (`https://www.ultralytics.com/license`), including that ONNX export does not automatically remove framework/weight obligations, and marked legal interpretations as `NOT VERIFIED`.
  4. Clarified that driver-reported CUDA `13.0` does not prove PyTorch CUDA is installed; referenced `https://pytorch.org/get-started/locally/` without prescribing unverified install commands.
  5. Added RescueNet semantic segmentation vs. mask-to-bbox vs. two-stage crop classification comparison and trade-offs.
  6. Separated official dataset, code, model, and mirror licenses; marked unconfirmed licenses (`UAVDT`, `AIDER` dataset) as `NOT VERIFIED`.
  7. Revised implementation sequence into Phases `3.1`–`3.4` with mandatory human verification and `severity_supported=false` guard.
