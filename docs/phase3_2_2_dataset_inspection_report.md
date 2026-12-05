# Phase 3.2.2 — Human Detection Dataset Inspection Report (AeroResQ)

**Phase:** Phase 3.2.2 — Dataset Inspection and Preparation Framework  
**Status:** Framework Implemented & Synthetic Tests Passed  
**Real Data Status:** `REAL DATASET INSPECTION: PENDING — no lawfully verified dataset supplied.`

---

## 1. Architecture & Modules Implemented

Created a modular, non-destructive inspection package under `src/aeroresq/dataset_inspection/` and a CLI entry point `scripts/inspect_human_dataset.py`:

- `config.py` — Supported datasets (`visdrone`, `okutama`, `heridal`, `sard`), image extensions, and small-object threshold (`< 1%` image area).
- `metadata.py` — `DatasetMetadata` schema and loader (`dataset_metadata.json`); defaults all unknown permission fields to `UNVERIFIED`.
- `image_inspector.py` — Non-destructive image readability, dimensions, file size, SHA-256 hashing, duplicate detection, and stdlib PNG/JPEG fallback when Pillow is absent.
- `annotation_parsers/`:
  - `visdrone.py` — Parses 8-field `.txt` rows; separates `pedestrian` (1) and `people` (2) before mapping to `potential_human`; flags ignored regions (`0`), zero-score rows, unknown categories, and malformed lines.
  - `okutama.py` — Parses spatio-temporal `.txt`/`.csv` rows (`Track_ID`, `Xmin..Ymax`, `Frame_ID`, actions); flags missing `Track_ID`s and unknown classes.
  - `heridal.py` — Parses Pascal VOC `.xml`; flags truncated/malformed XML and empty `<object>` lists.
  - `sard.py` — Parses YOLO `.txt` normalized boxes, converts to pixels when image dimensions exist, and flags invalid rows.
- `validators.py` — Checks negative coordinates, zero-width/height boxes, out-of-bounds boxes, duplicate annotations, and cross-split SHA-256 leakage (`train`/`val`/`test` overlap).
- `statistics.py` — Computes image counts, class counts, `potential_human` counts, resolution distribution, bbox size/area distributions, small-object counts, and split counts.
- `manifest.py` & `report_generator.py` — Orchestrates inspection and writes JSON manifests and Markdown reports without modifying source files.

---

## 2. Environment Versions (`ai_env`, Read-Only Inspection)

- **Python:** `3.12.5`
- **Pillow:** `13.0.0`
- **OpenCV (`cv2`):** `NOT INSTALLED`
- **Pandas:** `NOT INSTALLED`
- **PyTorch:** `2.14.1+cu130`
- **TorchVision:** `0.29.1+cu130`

*(No packages were installed or modified in `ai_env/` or `backend/.venv/`.)*

---

## 3. Dataset Availability & Real Inspection Status

- `data/raw/human_detection/{visdrone,okutama,heridal,sard}` directories were created and remain empty.
- **REAL DATASET INSPECTION: PENDING — no lawfully verified dataset supplied.**

---

## 4. Synthetic Fixture Test Results (Separated from Real Data)

Executed `ai_env\Scripts\pytest.exe tests_ai -v`:
- **Total Collected:** 21 (10 new dataset inspection tests + 11 Phase 3.1 foundation tests)
- **Passed:** 21 | **Failed:** 0
- Synthetic tests verified all 4 parsers, stdlib fallback when Pillow is mocked away, SHA-256 duplicate & cross-split overlap detection, bbox geometry validators, empty/missing directory handling (exit code `2`), critical-failure exit code `1`, and clean synthetic manifest/report generation (exit code `0`).

Backend regression check (`backend\.venv\Scripts\pytest.exe backend\tests -q`):
- **49 passed, 0 failed** (backend untouched).

---

## 5. Known Limitations & Unresolved Licensing Issues

1. **No Real Dataset Inspected Yet:** Dataset preparation is **not** complete until a lawfully obtained dataset is inspected with `scripts/inspect_human_dataset.py`.
2. **Unresolved Licenses:** VisDrone (`UNVERIFIED — authoritative dataset-use terms required`), HERIDAL & SARD canonical commercial permissions (`UNVERIFIED`), and Okutama-Action (`CC BY-NC-SA 3.0`, non-commercial).
3. **OpenCV/Pandas Absent in `ai_env`:** Handled cleanly via Pillow + Python standard library.

---

## 6. Readiness Recommendation for Phase 3.2.3

**Condition:** Obtain lawful sample data + populate `dataset_metadata.json`, run `python scripts/inspect_human_dataset.py --dataset <name> --path <dir>`, and review the generated quality report before proceeding to **Phase 3.2.3**.
