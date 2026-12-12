# VRU-Pulse CoERS 2027 — Animated Demo Video Studio (Remotion)

Generates the stylized **2D-character + 3D-perspective Indian road** intro and outro shots while keeping the mandatory **CoERS Rule-03 live repository proof** right in the middle:

* **0:00 – 0:20 (`ProblemIntro`)** — Rendered to `out/01_problem_intro_20s.mp4`
  Unlit dusk/night crossing, oncoming headlight glare bloom (`>240`), red close-pass (`0.41 m`) & pedestrian conflict (`0.92 m`) freeze-frame scan, CoERS 2024 evidence cards (`46.2%` 2W + `20.6%` pedestrian, `66.1%` aged 18–45), and `VRU-Pulse` hero handoff.
* **0:20 – 1:30 (`working_demo_70s.mp4`)** — **Your 70-second real screen capture of `run_app.bat`**
  Strictly follows CoERS Rule 03 (*"Show the product working from your repository, not slides"*).
* **1:30 – 2:00 (`ImpactOutro`)** — Rendered to `out/03_impact_outro_30s.mp4`
  Same 3D-perspective crossing transformed via Before/After wipe (Solar LED beacons `₹35k`, Raised tabletop zebra crossing `₹65k`, helmet pop-on `₹15k`), 4-stage architecture, honest Rule-02 benchmarks (`92.07% / 93.67%`, `Unknown <0.65`), deployers/roadmap, and Rule-01 open-source credits.

## Quick Commands

```powershell
# Re-render the 20s opening shot or 30s closing shot
npm run render:intro
npm run render:outro

# Live interactive browser preview
npm run studio
```

## Stitch the Final 2:00 Submission Video
1. Launch `..\run_app.bat` and record 70 seconds of live execution (`Hotspot Map` -> `Video Conflict Analyzer` -> `Interventions` -> `Rule-02 Failure Audit`).
2. Save your recording as `demo_video/public/working_demo_70s.mp4`.
3. Double-click `stitch_full_demo.bat` to export `demo_video/out/VRU_Pulse_CoERS_2027_Demo.mp4`.
