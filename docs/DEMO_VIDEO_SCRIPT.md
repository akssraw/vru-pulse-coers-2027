# CoERS 2027 — 2-Minute Demo Video Script (Tab 03)

> **Official CoERS Format:** Maximum 2:00 total · **20s Problem** + **70s Working Solution** + **30s Safety Impact & Next Steps**. Show the product working from your repository, not slides.

---

### 0:00 – 0:20 (20s) — The Problem on a Real Road
* **Visual:** Show a short real traffic/crossing clip (recorded safely from a sidewalk or dashcam) OR the opening screen showing two-wheelers & pedestrians sharing a busy/dimly lit junction.
* **Voiceover:**
  > "In India, two-wheeler riders and pedestrians make up over two-thirds of road deaths, and 66% of victims are aged 18 to 45. Most junctions only get fixed after fatal crashes show up in yearly reports—long after close-passes and poor night visibility have already put lives at risk."

### 0:20 – 1:30 (70s) — Working Solution Running from Repository
* **0:20 – 0:45 (25s) — Hotspot Map & SQL Ranking:**
  * Open the running Streamlit dashboard (`run_app.bat` or `.\.venv\Scripts\python.exe -m streamlit run app.py`).
  * Show Tab 1 (**Hotspot Map & Ranking**): hover over a red/orange corridor pin and point out the SQL `vru_risk_index` ranking unlit crossings without zebra markings.
* **0:45 – 1:15 (30s) — Live Video Conflict & Visibility Analyzer:**
  * Switch to Tab 2 (**Video Conflict Analyzer**). Select a real `.mp4` traffic clip from `data/videos/`, click **Run YOLOv8 + OpenCV Analysis**.
  * Show the annotated keyframes with two-wheeler/pedestrian boxes, close-pass proximity alerts, ambient luminance score, and the new `CV_VIDEO` session appearing in SQLite.
* **1:15 – 1:30 (15s) — Honest Failure Audit & Interventions:**
  * Briefly click Tab 3 (**Interventions & Charts**) showing lighting breakdowns + INR intervention recommendations, then Tab 4 (**Rule-02 Failure Audit**) clicking **Run Live Visibility Stress-Test Frames** to show night headlight glare & rain blur detection honestly.

### 1:30 – 2:00 (30s) — Safety Impact & What Happens Next
* **Visual:** Tab 5 (**SQL Console**) running a quick query + summary of pilot cost.
* **Voiceover:**
  > "VRU-Pulse runs 100% in open-source Python and SQL using existing cameras—no expensive roadside hardware needed. By catching near-misses and unlit crossings early, municipalities and campus safety teams can deploy targeted ₹15,000 to ₹65,000 lighting, crossing, and rider behavior fixes where they save the most lives. Everything shown runs directly from our GitHub repository."
