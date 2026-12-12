# VRU-Pulse: The Safety Layer Navigation Maps Ignore

> **CoERS IIT Madras Road Safety Hackathon 2027** — **Theme 02: Protecting Two-Wheeler Riders and Pedestrians** (Software-Only Track)

---

## 1. Theme and Problem

* **Hackathon Theme:** **Theme 02 — Protecting Two-Wheeler Riders and Pedestrians**
* **The Blind Spot:** Standard navigation apps judge roads strictly by car speed—marking fast, unlit Indian highways as **"Green (Fastest)"** even when oncoming headlight glare, missing zebra crossings, and sub-0.5m close-passes turn them into deadly traps after 6:00 PM. Meanwhile, CoERS 2024 figures show two-wheeler riders (**46.2%**) and pedestrians (**20.6%**) suffer over two-thirds of road fatalities, with **66.1%** aged **18–45**.

## 2. Solution Overview (Direction A: Vision → Safe-Route Shield → Fixes)

**VRU-Pulse** is a software-only **Python + SQL** platform that connects real camera physics to **live commuter safety tonight** and **targeted infrastructure upgrades tomorrow** (`₹0` new roadside hardware):
1. **Analyze Road Video (`1️⃣`):** Runs `YOLOv8n` (plus drop-in `indian_vru_yolov8.pt` support for `autorickshaw`/`rider`), `SimpleTrackAssigner`, fine-tuned `YOLOv8n-cls` (`models/helmet_yolov8.pt`), ground-plane `y2` depth alignment, camera-plane meter/km/h calibration, and OpenCV ambient luminance/glare/rain-blur scoring.
2. **Live Safe-Route Shield (`2️⃣`):** Queries real OpenStreetMap OSRM candidate routes and scores them against SQLite's video-audited hazards using empirically calibrated MoRTH multipliers (`1.361×` low-visibility lethality from `data/routing_calibration.json`)—steering riders around high-glare close-pass corridors or activating `300m` blind-spot caution advisories.
3. **Fixes, Impact & Priority Map (`3️⃣`):** Ranks junctions with plain-English `Why Flagged` labels, tracks `Baseline` vs. `Post-Intervention` drops (`vw_pilot_impact_comparison`), and exports Engineering Audits + 18–45 Behavioral Action Briefs (`.md`).
4. **Honest AI Limits (`4️⃣`):** Explicitly benchmarks `92.07%` Daylight / `93.67%` Low-Light helmet accuracy with an `Unknown (<0.65)` uncertainty abstention gate and documents glare/blur failure bounds (Rule 02).

## 3. Architecture

```text
[Existing Dashcam / Bus / CCTV Clip]
        │
        └──► cv_analyzer.py + visibility.py + conflict_math.py + calibration.py
                  │  (0.41m close-passes, crossing conflicts, glare/blur, Unknown <0.65)
                  ▼
        [SQLite: data/vru_pulse.db] ◄── [MoRTH Empirical Calibration + OSM Infrastructure]
                  │
                  ├──► routing.py (OSRM Live + routes_cache.json + Safe-Route Scoring)
                  │       └─► Standard Fastest (Green for Cars) vs VRU-Pulse Safe Route + 300m Alerts
                  │
                  └──► app.py (Modern Dark-Slate 4-Tab Streamlit Dashboard)
                          1. Analyze Road Video
                          2. Live Safe-Route Shield
                          3. Fixes, Impact & Priority Map
                          4. AI Accuracy & Limits (+ Read-Only SQL Console)
```

## 4. Setup and Run

```powershell
# Quick launch on Windows
.\run_app.bat

# Recalibrate empirical Safe-Route weights from data/raw/ MoRTH CSVs
.\.venv\Scripts\python.exe scripts\calibrate_routing_weights.py

# Analyze any road clip (supports Baseline or Post-Intervention phase tags)
.\.venv\Scripts\python.exe scripts\analyze_video.py --video data\videos\yt_indian_footpath_road.mp4 --corridor CORR_OD_NH16 --stride 6 --pilot-phase Baseline

# Build modernized 9-slide pitch deck
.\.venv\Scripts\python.exe scripts\build_pitch_deck.py

# Run all 19 automated unit tests + Streamlit AppTest
.\.venv\Scripts\python.exe -m pytest -v
```

## 5. Data, Models & Rule-01 / Rule-02 Transparency

* **Open Datasets & Media ([data/DATA_CREDITS.md](data/DATA_CREDITS.md)):** `shravya11/bike-helmet-dataset` (`CC-BY-4.0`), OpenStreetMap + OSRM (`ODbL`), 9 public MoRTH/Tamil Nadu Indian crash CSVs (`464,910` national time-of-day rows + `35,975` non-helmet fatalities calibrating `data/routing_calibration.json`), Wikimedia Commons `Street_in_Mumbai_01.webm` (`CC0`), Intel IoT DevKit (`Apache-2.0`), and `yt_indian_footpath_road.mp4` evaluation clip.
* **Colab GPU Fine-Tuning ([notebooks/finetune_indian_vru_colab.ipynb](notebooks/finetune_indian_vru_colab.ipynb)):** Turnkey T4 pipeline for training 5-class Indian weights (`person`, `rider`, `motorcycle`, `autorickshaw`, `car`) with IDD + synthetic dusk/glare augmentations (`models/indian_vru_yolov8.pt`).
* **Demo Video Pipeline ([demo_video/](demo_video/)):** Pre-rendered `01_problem_intro_20s.mp4` and `03_impact_outro_30s.mp4` (`1080p @ 30fps`, `48 kHz` neural voiceover + sidechain-ducked SFX) plus `stitch_full_demo.bat` to splice your 70s `working_demo_70s.mp4` screen capture into a Rule-03 compliant 2:00 video.
