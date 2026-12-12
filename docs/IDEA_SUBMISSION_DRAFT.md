# CoERS 2027 — Idea Submission Draft (Tab 01)

Copy-paste these 8 fields directly into the Unstop submission form:

---

### 1. Theme
**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians**

### 2. Problem definition
Two-wheeler riders and pedestrians face severe collision risk on unlit urban/peri-urban roads and crossings after 6:00 PM, where oncoming headlight glare masks people on foot and fast vehicles graze riders within sub-meter clearances. Current systems fail in two ways: national crash dashboards only flag blackspots *after* fatal crashes accumulate, while Google-style navigation apps judge roads strictly by car speed—marking fast, pitch-dark highways as **"Green (Fastest)"** even when they are the deadliest corridors for two-wheelers and pedestrians.

### 3. Road users and place
Two-wheeler riders (heavily concentrated in ages 18–45) and pedestrians navigating unlit urban arterials, market crossings, and college/campus corridors in India during evening peak and night hours (6:00 PM – 11:00 PM) and rainy visibility conditions.

### 4. Proposed solution
**VRU-Pulse** (*Vulnerable Road User Intelligence*) is a software-only **Python + SQL** platform built around the **Safety Layer that navigation maps ignore**. Using existing dashcam, campus bus, or CCTV clips (`₹0` new hardware), `YOLOv8n`, a fine-tuned `YOLOv8n-cls` helmet classifier (`92.07%` Day / `93.67%` Low-Light accuracy on `CC-BY-4.0` crops with an `Unknown <0.65` Rule-02 uncertainty gate), and OpenCV metric calibration (`clearance_m` & `km/h`), it detects close-passes, pedestrian cut-ins, triple-riding, and headlight glare blindness. Those verified video hazards immediately feed an **OSRM + OpenStreetMap Live Safe-Route Shield** that routes two-wheelers and pedestrians away from dark blind spots *tonight* (or fires 300m caution alerts on single highways), while logging `Baseline` vs. `Post-Intervention` SQL proof and ₹5k–₹65k fix plans for permanent corridor upgrades.

### 5. Novelty
Unlike mocked "night safe-route" apps that rely on incomplete OpenStreetMap streetlamp tags, or standard YOLO helmet trackers that stop at counting bounding boxes inside a control room, VRU-Pulse connects **real video near-miss & glare physics** (`0.41 m` close-passes, `y2` ground-plane perspective depth guard, empirically calibrated `1.361×` MoRTH low-visibility multiplier) directly to **live commuter Safe-Route navigation & 300m blind-spot alerts tonight** plus **before-vs-after SQL accountability tomorrow**—with zero roadside hardware.

### 6. Road safety impact
* **Immediate Commuter Impact (Zero Wait for Municipal Budgets):** Protects 18–45 two-wheeler riders and pedestrians *tonight* by steering trips around video-verified dark close-pass corridors (e.g., `NH-16 Rasulgarh` fastest route `41.1/100` vs. bypass `96.0/100` in real OSRM routing).
* **Long-Term Infrastructure Impact:** Measures near-miss conflict rates (`events_per_100_frames`), Night/Low-Light Exposure %, and before-vs-after pilot drops in SQL (`vw_pilot_impact_comparison`), letting municipalities fix the highest-risk junctions *before* deaths appear in iRAD/eDAR.

### 7. Evidence
2024 national road safety statistics cited by CoERS IIT Madras show two-wheeler riders (**46.2%**) and pedestrians (**20.6%**) represent over two-thirds of all Indian fatalities, with ages **18–45** accounting for **66.1%**. Ingested MoRTH 2017 crash records inside our SQLite database (`464,910` national crashes) further confirm that **6:00 PM – 9:00 PM (`85,686` crashes)** is the deadliest 3-hour window (`1.24×` daytime average) and low-visibility foggy/misty crashes carry **1.361× higher lethality** (`41.10%` vs. `30.19%` clear daylight), alongside `35,975` annual non-helmet rider/pillion fatalities.

### 8. Feasibility
* **Who deploys it:** Everyday 18–45 riders, delivery fleets, and campus shuttles (via Safe-Route Shield & dashcam clips at **₹0**), alongside Smart City ICCC, Municipal PWD/NHAI, Traffic Police, and Campus Safety Cells.
* **Rough cost:** **₹0 new roadside hardware**; runs in open-source Python + SQLite/PostgreSQL on an existing PC or ~₹2,000–₹5,000/month cloud server, matching hazards to ₹5,000–₹65,000 localized upgrades.
