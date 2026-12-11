# CoERS 2027 — Pitch Deck Outline (9 Slides, Tab 04)

> Follows the official CoERS guideline: **10 slides or fewer recommended · "Novelty first, then the solution."**

---

### Slide 1 — Title & Theme Fit
* **Title:** VRU-Pulse: Proactive Two-Wheeler & Pedestrian Safety Intelligence
* **Theme:** Theme 02 — Protecting Two-Wheeler Riders and Pedestrians (Software-Only Track)
* **Team:** Solo Developer (Python + SQL)

### Slide 2 — Novelty First (Why Existing Solutions Miss the Mark)
* Comparison Table:
  * *Static Crash Records (Annual Reports):* Lagging — waits for deaths before flagging a crossing.
  * *Standard Helmet/ANPR AI:* Punitive only, ignores pedestrians, fails silently at night.
  * *VRU-Pulse (Ours):* **Zero new hardware** · Detects **close-passes + crossing conflicts + night headlight glare/invisibility** · Ranks fixes in SQL with INR cost estimates.

### Slide 3 — The Problem & Evidence (Theme 02 Stats)
* Visual highlight of CoERS 2024 figures: **46.2%** Two-Wheeler deaths + **20.6%** Pedestrian deaths (>2/3 of total fatalities) + **66.1%** aged 18–45.
* Concrete scenario: An unlit peri-urban or campus crossing at 7:30 PM where oncoming glare hides pedestrians and fast vehicles graze two-wheelers.

### Slide 4 — The Solution & Dual-View System Architecture
* Clean diagram: Road Video (`.mp4`/`.webm`) → `YOLOv8n + OpenCV` (Close-Pass, Crossing Conflict, Ground-Plane `y2` Depth Guard, Luminance/Glare) → `SQLite` (`vw_corridor_risk_summary`, `real_crash_records`, `osm_infrastructure`) → **5-Tab Streamlit Dashboard** (Folium Hotspot Map, Video Analyzer, Intervention Planner, Rule-02 Failure Audit, SQL Console).

### Slide 5 — Current Stage & Honest Test Results (Rule 02)
* **Stage:** Working End-to-End Software PoC (`12/12` automated tests passing, reproducible via `uv` or `pip`).
* Show before/after annotated keyframes (e.g., `Street_in_Mumbai_01.webm` where ground-plane `y2` alignment eliminated footbridge-to-lane perspective false positives).
* **Honest Stress Test (Night & Rain):** Explicitly present frame luminance/glare failure bounds (headlight bloom >240 saturating pedestrians, motion blur <45 Laplacian variance, dark-crop `Unknown` headgear fallback, monocular 2D vs 3D homography limitation).

### Slide 6 — Road Safety Impact & Measurement
* How SQL tracks before-vs-after impact: Composite **VRU Risk Index (0–100)** combining near-miss count, low-light exposure, crossing geometry (`has_streetlights`, `has_zebra_crossing`), and historical baselines.
* Outcome: Prioritizing the highest-risk 10% of crossings prevents injuries *before* fatalities occur.

### Slide 7 — Feasibility, Cost & Adoption
* **Software Cost:** Open-source Python + SQLite/PostgreSQL; reuses existing Smart City ICCC cameras or low-cost phone/dashcam surveys (`₹0` new roadside hardware).
* **Pilot Deployers:** Municipal Engineering / PWD (lighting & tabletop crossings ₹35k–₹65k), Traffic Police (peak-hour patrols ₹5k), Campus Safety Cells (18–45 helmet nudges ₹15k).

### Slide 8 — Scalability Roadmap
* **Phase 1 (Jan 2027):** Pilot on 5–10 high-risk crossings using recorded dashcam + municipal CCTV clips.
* **Phase 2 (Q2 2027):** Fine-tune custom Indian helmet + nighttime pedestrian YOLO model on IDD/Odisha road clips; add PostgreSQL/PostGIS multi-district backend.
* **Phase 3:** iRAD/eDAR schema export so CoERS/State Road Safety Cells ingest near-miss metrics alongside crash records.

### Slide 9 — Team & Open-Source Credits
* Solo builder profile + tech stack (Python, SQL, YOLOv8, OpenCV, Streamlit, Folium, Plotly) + proper attribution of open-source tools/datasets (Rule 01).
