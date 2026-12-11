# CoERS 2027 — Idea Submission Draft (Tab 01)

Copy-paste these 8 fields directly into the Unstop submission form:

---

### 1. Theme
**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians**

### 2. Problem definition
Two-wheeler riders and pedestrians face severe collision risk at unlit urban/peri-urban crossings, campus/market junctions, and highway-adjacent stretches where fast-moving vehicles pass too closely or fail to see vulnerable road users at dusk and night. Current road safety planning depends on lagging annual fatality records after crashes occur, while standard traffic AI tools focus only on daytime helmet challans and ignore pedestrian crossing conflicts, night visibility gaps, and near-miss corridors.

### 3. Road users and place
Two-wheeler riders (heavily concentrated in ages 18–45) and pedestrians crossing poorly lit urban arterials, university/market junctions, and peri-urban highway crossings in India, particularly during evening rush and dark hours (6:00 PM – 11:00 PM) and rainy weather.

### 4. Proposed solution
**VRU-Pulse** is a software-only **Python + SQL** platform that converts existing traffic CCTV, dashcam, or mobile-recorded road videos into proactive safety intelligence. Using `YOLOv8n`, a custom fine-tuned `YOLOv8n-cls` helmet classifier (`92.1%` Day / `93.7%` Low-Light accuracy on `CC-BY-4.0` crops), and OpenCV camera-plane calibration (4-point road homography or vehicle-scale meter/km/h estimation), it detects two-wheelers, riders, pedestrians, close-pass clearance in meters, crossing conflicts, triple-riding, and night/glare invisibility. Every session is tagged `Baseline` vs. `Post-Intervention` inside SQLite to rank high-risk crossings, track before-vs-after pilot impact, and export audit reports inside a 5-view Streamlit + Folium dashboard.

### 5. Novelty
Unlike punitive-only daytime helmet/ANPR systems or static historical crash maps, VRU-Pulse combines **proactive metric close-pass detection (`clearance_m`, `km/h`)**, **ambient luminance & headlight-glare invisibility scoring**, **ground-plane `y2` perspective depth filtering**, and **built-in Baseline vs. Post-Intervention SQL pilot evaluation** inside one reproducible Python + SQL pipeline—requiring zero new roadside hardware and transparently reporting night/rain failure bounds.

### 6. Road safety impact
* **Target Outcome:** Enable municipal corporations, traffic police, and campus authorities to identify the top 10% highest-risk VRU crossings early and deploy targeted low-cost lighting, zebra crossings, and 18–45 rider behavior nudges.
* **Measurable Metrics (tracked in SQL):** Near-miss frequency per video session, Night/Low-Light Exposure %, Composite VRU Risk Index (0–100), and before-vs-after conflict severity drops post-intervention.

### 7. Evidence
2024 national road safety statistics presented by CoERS IIT Madras show two-wheeler occupants (**46.2%**) and pedestrians (**20.6%**) represent over two-thirds of all road deaths, and the **18–45** age group accounts for **66.1%** of deaths. Traffic Conflict Technique (TCT) research establishes near-miss spatial proximity and time-to-collision proxies as reliable leading indicators of fatal crash hotspots.

### 8. Feasibility
* **Who deploys it:** Smart City Integrated Command & Control Centers (ICCC), Municipal Engineering Cells, State Traffic Police, and University/Industrial Campus Safety Teams.
* **Rough cost:** **₹0 new roadside hardware** when analyzing existing CCTV/dashcam clips; software deploys using open-source Python + SQLite/PostgreSQL on an existing local workstation or entry-level cloud server (~₹2,000–₹5,000/month), recommending low-cost physical upgrades (₹5,000–₹65,000 per hotspot).
