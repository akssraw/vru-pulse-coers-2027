# VRU-Pulse: Proactive Two-Wheeler & Pedestrian Risk Intelligence

> **CoERS IIT Madras Road Safety Hackathon 2027** — **Theme 02: Protecting Two-Wheeler Riders and Pedestrians** (Software-Only Track)

---

## 1. Theme and Problem

* **Hackathon Theme:** **Theme 02 — Protecting Two-Wheeler Riders and Pedestrians**
* **Problem Statement:** According to 2024 Indian crash figures highlighted by CoERS, two-wheeler occupants (**46.2%**) and pedestrians (**20.6%**) account for more than two-thirds of road deaths, while individuals aged **18–45** account for **66.1%** of fatalities. At unlit urban/peri-urban crossings and highway market edges, two-wheelers and pedestrians face severe risk from close-passing vehicles and poor night visibility—yet authorities typically act only *after* lagging annual fatality reports accumulate.

## 2. Solution Overview

**VRU-Pulse** is a software-only **Python + SQL** intelligence platform built for **Municipal Corporations, Smart City Traffic Command Centers (ICCC), State PWD/NHAI units, and Campus Safety Cells**. Using existing traffic CCTV, dashcam, or phone-recorded road videos (zero new roadside hardware), it:
1. Detects two-wheelers, riders, pedestrians, and four-wheelers/heavy vehicles (`YOLOv8n` + ByteTrack).
2. Computes **Near-Miss / Close-Pass Risk**, **Crossing Conflicts**, **Triple-Riding**, and **Ambient Frame Luminance / Night Headlight Glare** (`OpenCV` + pure-Python kinematic heuristics).
3. Logs structured risk telemetry into a normalized **SQLite SQL database** (`sql/schema.sql`) with analytical SQL risk-ranking views (`vw_corridor_risk_summary`, `vw_lighting_conflict_breakdown`).
4. Recommends **low-cost visibility, safe-crossing, and 18–45 behavior-change interventions** with estimated INR budgets inside a 5-tab **Streamlit + Folium + Plotly** dashboard.

## 3. How It Works (Architecture)

```text
[Road Video / Dashcam .mp4]
        │
        ├──► visibility.py (OpenCV: Mean Luminance, Night Glare Ratio, Rain/Motion Blur)
        │
        └──► cv_analyzer.py (YOLOv8n + ByteTrack)
                  │
                  └──► conflict_math.py (Rider-Motorcycle Pairing, Triple-Riding,
                                         Close-Pass Gap, TTC Proxy, Crossing Risk)
                            │
                            ▼
                  [SQLite: data/vru_pulse.db]
                  ├── corridors, analysis_sessions, vru_events
                  ├── historical_crashes, interventions, benchmark_runs
                  └── Views: vw_corridor_risk_summary, vw_lighting_conflict_breakdown
                            │
                            ▼
                  [app.py: 5-Tab Streamlit Dashboard]
                  ├── 1. Hotspot Map & SQL Risk Ranking (Folium)
                  ├── 2. Video Conflict & Visibility Analyzer
                  ├── 3. Lighting Charts & Intervention Cost Planner (Plotly)
                  ├── 4. Rule-02 Honest Failure & Benchmark Audit
                  └── 5. Read-Only Live SQL Console
```

## 4. Setup and Run

### Quick Launch (Windows)
Double-click `run_app.bat` to open the dashboard (`http://localhost:8501`), or `run_tests.bat` to run the unit tests.

### Option A: Using `uv` (Recommended — Auto-manages Python 3.12)
```powershell
uv sync
uv run python scripts/init_db.py
uv run python scripts/run_benchmarks.py
uv run streamlit run app.py
```

### Option B: Standard `pip` (Python 3.11 – 3.13)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/init_db.py
python scripts/run_benchmarks.py
streamlit run app.py
```

### Run CLI Video Analyzer & Unit Tests
```powershell
# Fetch public OSM infrastructure, Indian crash CSVs, and open-license sample videos
.\.venv\Scripts\python.exe scripts\fetch_open_datasets.py

# Analyze any .mp4 / .webm traffic clip into SQLite
.\.venv\Scripts\python.exe scripts\analyze_video.py --video data\videos\Street_in_Mumbai_01.webm --corridor CORR_OD_PURI_MKT --stride 4 --conf 0.25

# Run automated unit & CV integration tests
.\.venv\Scripts\python.exe -m pytest -v
```

## 5. Data, Models & Open-Source Credits (Rule 01)

* **Data Transparency:** Starter corridor baselines (`is_synthetic_baseline=1`) and simulation events (`source_mode='SYNTHETIC_DEMO'`) are illustrative demo data aligned proportionally to MoRTH/CoERS 2024 Theme 02 statistics. Real ingested public Indian crash CSV datasets (`real_crash_records`, 88 rows from 9 CSVs), OpenStreetMap infrastructure audits (`osm_infrastructure`, 3/6 corridors audited cleanly; remaining 3 retryable via `--osm-only`), and real open-license video runs (`source_mode='CV_VIDEO'`) are stored separately and fully credited in [data/DATA_CREDITS.md](data/DATA_CREDITS.md).
* **Third-Party Libraries & Models:**
  * [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) (`yolov8n.pt` pretrained on COCO classes: `person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck`). Optional custom Indian helmet weights can be placed at `models/helmet_yolov8.pt`.
  * [OpenCV](https://opencv.org/) for frame decoding, grayscale luminance, Laplacian blur, and overlay rendering.
  * [Streamlit](https://streamlit.io/), [Folium](https://python-visualization.github.io/folium/), [Plotly](https://plotly.com/python/), [SQLite](https://www.sqlite.org/), and [Pandas](https://pandas.pydata.org/).
* **Recommended Real Indian Datasets for Scaling:** Indian Driving Dataset (IDD, IIIT Hyderabad) and Roboflow/Kaggle Indian Helmet detection datasets.

## 6. Results, Conditions & Honest Failure Modes (Rule 02)

* **Verified Test & Stress-Test Results:**
  * Automated suite: **12 / 12 tests passed** (`pytest -v` — verified after final edits), covering SQLite schema & views, rider-motorcycle pairing, ground-plane `y2` depth alignment, bicycle vs. motorcycle separation, `SimpleTrackAssigner`, triple-riding & close-pass/TTC math, visibility scoring, open-dataset manifest helpers, and end-to-end `YOLOv8n` + OpenCV video logging.
  * Real Open-License Video Runs (`CV_VIDEO` — after ground-plane & bicycle refinements):
    * `Street_in_Mumbai_01.webm` (CC0): `165` frames analyzed (`stride=4`), `32` VRU conflict/low-light events logged, `Night (Lum=64.27)`, `107.06 ms/frame` avg CPU latency (foreground-to-background false-positive reduced cleanly).
    * `intel_person_bicycle_car.mp4` (Apache-2.0): `162` frames analyzed (`stride=4`), `0` false-positive events (bicycle rider no longer falsely flagged for motorcycle helmet violation), `Day (Lum=135.58)`, `79.86 ms/frame` avg CPU latency.
  * Visibility stress-frame latency (CPU): `2.8 ms/frame` (Daylight Clear, `Lum=179.07`), `3.08 ms/frame` (Night Headlight Glare, `Lum=25.92`), and `3.18 ms/frame` (Rain / Motion Blur, `Lum=77.37`, `Blur=0.05`).
  * Full benchmark table is stored in SQLite (`benchmark_runs`) and viewable inside the **Rule-02 Failure Audit** tab.
* **Documented Failure Modes (Where Accuracy Degrades):**
  1. **Headlight Bloom at Night:** Unshielded oncoming headlights saturate pixels (`>240`) and mask adjacent dark-clothed pedestrians, lowering COCO `person` recall.
  2. **Heavy Rain & Motion Blur:** Blurred frames (Laplacian variance `< 45`) soften bounding edges, causing intermittent tracking ID switches and missed rider-motorcycle pairing.
  3. **Headgear Heuristic Preview:** Without custom fine-tuned helmet weights (`models/helmet_yolov8.pt`), the fallback HSV/edge headgear heuristic can confuse dark matte helmets with dark hair or fail in shadows; low-confidence/dark head crops therefore report `Unknown` instead of guessing.
  4. **Monocular 2D Depth Limitation:** Even with our ground-plane contact (`y2`) alignment and scale-ratio guard (`_are_same_depth_plane`) + configurable carriageway ROI reducing foreground/footbridge false positives, monocular 2D pixel distance cannot replace calibrated 3D homography on steep camera angles.
