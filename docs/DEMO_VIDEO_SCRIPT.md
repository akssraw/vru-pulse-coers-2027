# CoERS 2027 — 2-Minute Demo Video Script (Tab 03)

> **Official CoERS Format:** Maximum 2:00 total · **20s Problem** + **70s Working Solution** + **30s Safety Impact & Next Steps**. Show the product working from your repository, not slides.
>
> **Pre-Rendered Intro & Outro Included (`demo_video/`):** Your animated 2D-character + 3D-perspective **20s Intro (`demo_video/out/01_problem_intro_20s.mp4`)** and **30s Outro (`demo_video/out/03_impact_outro_30s.mp4`)** are already rendered with 48 kHz studio voiceover + SFX! Record your **70-second middle live Streamlit walkthrough** below, drop it at `demo_video/public/working_demo_70s.mp4`, and run `demo_video/stitch_full_demo.bat` to export the complete `2:00` video.

---

### 0:00 – 0:20 (20s) — Pre-Rendered Animated Intro (`01_problem_intro_20s.mp4`)
* Features the unlit 3D dusk crossing, oncoming headlight glare bloom, bullet-time `0.41 m` close-pass & `0.92 m` crossing freeze, CoERS 2024 stats (`46.2% + 20.6%`, `66.1%`), and `VRU-Pulse` hero handoff.

### 0:20 – 1:30 (70s) — Live Screen Capture Running from Repository (`run_app.bat`)
* **0:20 – 0:42 (22s) — Tab 1 (`1️⃣ Analyze Road Video`):**
  * Show the open Streamlit dashboard (`http://localhost:8501`). Point out `Session #17` (`yt_indian_footpath_road.mp4`: `109` safety events, `0.41 m` avg close-pass gap, `34` crossing conflicts, `47` no-helmet flags) and the real bounding-box screenshots.
  * Point out the green callout: detections feed directly into **Tab 2 (`Live Safe-Route Shield`)**.
* **0:42 – 1:12 (30s) — Tab 2 (`2️⃣ Live Safe-Route Shield` — The Missing Safety Layer):**
  * Switch to **Tab 2**. Show `Bhubaneswar · Vani Vihar → Hanspal (NH-16 Rasulgarh)` in **Evening / Night**:
  * Point out the side-by-side comparison: **Standard Maps Fastest (`8.8 min`, `Safety 41.1/100`)** cuts straight through the red unlit `NH-16` hazard circle, while **VRU-Pulse Safe Route (`13.8 min`, `Safety 96.0/100`)** detours safely around it—backed by `300m Spoken Co-Pilot Cautions`.
  * Quickly toggle `Odisha Rural · Uttara → Pipili` to show `Single Highway · Caution Mode` where no bypass exists.
* **1:12 – 1:30 (18s) — Tab 3 & Tab 4 (Before/After + Rule-02 Honesty):**
  * Click **Tab 3 (`3️⃣ Fixes, Impact & Map`)** showing the **Priority Map (`Why Flagged`)**, **`Pilot Delta (-100.0% Risk Rate)`**, and **18–45 Behavioral Brief**.
  * Briefly click **Tab 4 (`4️⃣ AI Accuracy & Limits`)** showing `92.07%` / `93.67%` Helmet AI and `Unknown (<0.65)` honesty limits.

### 1:30 – 2:00 (30s) — Pre-Rendered Animated Outro (`03_impact_outro_30s.mp4`)
* Features the Before/After illuminated corridor split-wipe, pipeline summary, Rule-02 honesty metrics, deployers/roadmap, and Rule-01 open-source credits.
