# Phase 3.2.1 Dataset Research Report — AeroResQ Pipeline A

**Phase:** Phase 3.2.1 (Research & Feasibility Only)  
**Target Pipeline:** Pipeline A — Aerial Potential Human Detection

---

## 1. Executive Summary

Five aerial datasets (**VisDrone**, **Okutama-Action**, **HERIDAL**, **SARD**, and **UAVDT**) were evaluated for technical feasibility, annotation quality, licensing evidence, and 6 GB VRAM compatibility without downloading datasets or modifying code.

- **Technical Primary Candidate (Not Legally Cleared):** **VisDrone** (`Suitable` technically) — large-scale UAV dataset with `pedestrian` and `people` bounding boxes and video tracking, but dataset license is **`UNVERIFIED — authoritative dataset-use terms required`** (no standalone `LICENSE` file in `VisDrone/VisDrone-Dataset`).
- **Technical Backup Candidate (Subject to License Compliance):** **Okutama-Action** (`Potentially suitable` technically) — official `CC BY-NC-SA 3.0` UAV video at 10–45 m altitude with `Track_ID`s and diverse postures; commercial use is prohibited without author permission.
- **Rejected for Pipeline A:** **UAVDT** (`Limited suitability`) — annotates vehicles (`car`, `truck`, `bus`) only, with zero human annotations.

---

## 2. Key Findings (Technical Suitability vs. Legal Permission)

| Dataset | Human Class? | Technical Suitability | Legal / License Status |
| :--- | :--- | :--- | :--- |
| **VisDrone** | Yes (`pedestrian`, `people`) | **Suitable** | **`UNVERIFIED — authoritative dataset-use terms required`** |
| **Okutama-Action** | Yes (12 action labels) | **Potentially suitable** | **Verified Non-Commercial (`CC BY-NC-SA 3.0`)**; commercial use prohibited |
| **HERIDAL** | Yes (`person`) | **Potentially suitable** | **`UNVERIFIED`** (mirror CC BY tags do not cover canonical upstream terms) |
| **SARD** | Yes (`Human` / 6 poses) | **Potentially suitable** | **`UNVERIFIED`** (mirror MIT tags do not cover canonical upstream terms) |
| **UAVDT** | **No** (vehicles only) | **Limited suitability** | Non-commercial academic (unsuitable for Pipeline A) |

---

## 3. License Evidence and Remaining Restrictions

- **Sources Consulted (Access Date: 2026-12-04):**
  - VisDrone: `https://github.com/VisDrone/VisDrone-Dataset` and `https://aiskyeye.com/`
  - Okutama-Action: `http://okutama-action.org/` and `https://github.com/miquelmarti/Okutama-Action`
  - HERIDAL: University of Split / MDPI papers (`https://www.mdpi.com/`)
  - SARD: Springer LNCS (`https://doi.org/10.1007/978-3-031-08421-8_22`)
  - UAVDT: ECCV 2018 / IJCV 2019 (`https://github.com/dataset-ninja/uavdt`)
- **Remaining Restrictions:**
  1. Permission to download does not equal permission to use, redistribute, commercially deploy, or distribute trained weights.
  2. Community mirror licenses (Kaggle/Roboflow) do **not** automatically cover original images or trained models.
  3. None of the evaluated datasets are cleared for commercial deployment.

---

## 4. Recommendation for Phase 3.2.2

**Conditional GO (Lawful Academic Inspection Only — No Commercial Readiness Claimed):**  
Dataset inspection in Phase 3.2.2 may proceed **only** with lawfully obtained sample data under applicable access terms. Do **not** redistribute source images or annotations, keep all unresolved permissions documented, and keep `ai_env/` isolated from `backend/.venv/`.
