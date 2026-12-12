# Beginner Step-by-Step Guide (Running, Recording & Submitting)

This project was built so you can run everything with simple terminal commands—even if this is your first Python + SQL hackathon.

---

## 1. What Each Folder Does
* `app.py` — Your 5-tab web dashboard (maps, video analyzer, charts, failure audit, SQL console).
* `src/vru_pulse/` — Core Python logic:
  * `visibility.py` — Measures brightness, night headlight glare, and rain/blur on every video frame.
  * `conflict_math.py` — Matches riders to motorcycles, flags triple-riding, and checks close-passes & pedestrian crossing conflicts.
  * `cv_analyzer.py` — Runs the YOLOv8 AI detector on real `.mp4` videos and saves detections into SQLite.
  * `database.py` & `sql/schema.sql` — Your SQLite SQL database tables and analytical ranking views.
* `scripts/` — One-line helper scripts (`init_db.py`, `analyze_video.py`, `run_benchmarks.py`).
* `demo_video/` — Remotion animated video studio generating your 20s Problem Intro & 30s Impact Outro (`out/`) plus `stitch_full_demo.bat` to combine them around your 70s live dashboard capture.
* `docs/` — Your ready-to-use Idea Submission text, 9-slide Pitch Deck outline, and 2-minute Demo Video script.

---

## 2. How to Launch the App on Your Laptop

**Easiest way:** Double-click `run_app.bat` in the project folder to start the dashboard (`http://localhost:8501`), or double-click `run_tests.bat` to verify tests.

Or open PowerShell inside the project folder (`IIT madras protyo`) and run:

```powershell
# 1. Start the web dashboard (runs on http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If you ever want to reset the database back to clean starter data:
```powershell
.\.venv\Scripts\python.exe scripts\init_db.py
.\.venv\Scripts\python.exe scripts\run_benchmarks.py
```

---

## 3. Adding a Real Road Video Before Recording Your Demo (Highly Recommended!)
Right now, the database starts with clearly labeled **Synthetic Demo** runs so all charts and maps work immediately. To show **real AI video detection (`CV_VIDEO`)** in your 2-minute video:
1. Safely record a **15–30 second `.mp4` clip** from a pedestrian footpath or overpass showing two-wheelers and pedestrians crossing a road (or use a Creative Commons Indian traffic video).
2. Save it inside `data\videos\my_junction.mp4`.
3. Open **Tab 2 (Video Conflict Analyzer)** in the Streamlit app, pick your video, and click **Run YOLOv8 + OpenCV Analysis**.
4. Your real detected events will immediately update the SQL database, map, and charts!

---

## 4. Recording & Submission Checklist (Before 20 December 2026)
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -v` (or `run_tests.bat`) and confirm all tests pass.
- [ ] Run at least 1 real `.mp4` clip in Tab 2 so judges see live `CV_VIDEO` annotations.
- [ ] Create a public GitHub repository, commit all code (`.gitignore` already excludes `.venv/` and `.db` temp files—keep `README.md`, `sql/`, `src/`, `scripts/`, `tests/`, `app.py`, `pyproject.toml`, `requirements.txt`).
- [ ] Record your **70-second live Streamlit screen recording** using OBS Studio or Windows Clipchamp (`Hotspot Map` -> `Video Conflict Analyzer` -> `Interventions` -> `Rule-02 Failure Audit`), save it as `demo_video\public\working_demo_70s.mp4`, and run `demo_video\stitch_full_demo.bat` to splice your animated 20s Intro + 70s live repo proof + 30s Outro into `demo_video\out\VRU_Pulse_CoERS_2027_Demo.mp4`.
- [ ] Build your **≤ 10-slide PDF/PPTX deck** using `docs/PITCH_DECK_OUTLINE.md`.
- [ ] Submit Idea text (`docs/IDEA_SUBMISSION_DRAFT.md`), GitHub repo URL, Demo Video, and Pitch Deck on Unstop before **20 December 2026**.
