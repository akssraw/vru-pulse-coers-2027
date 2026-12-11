"""Generate a clean 9-slide CoERS 2027 PowerPoint pitch deck (.pptx) with real keyframes."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from vru_pulse.config import DATA_DIR, ROOT_DIR

DOCS_DIR = ROOT_DIR / "docs"
OUTPUT_PPTX = DOCS_DIR / "VRU_Pulse_CoERS_2027_Pitch_Deck.pptx"

NAVY = RGBColor(15, 29, 54)
ACCENT = RGBColor(245, 158, 11)
SLATE = RGBColor(51, 65, 85)
LIGHT_BG = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)


def _style_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, title: str, badge: str) -> None:
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(9.5), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    btb = slide.shapes.add_textbox(Inches(10.0), Inches(0.28), Inches(2.9), Inches(0.5))
    bp = btb.text_frame.paragraphs[0]
    bp.text = badge
    bp.font.size = Pt(13)
    bp.font.bold = True
    bp.font.color.rgb = ACCENT


def _add_bullets(slide, items: list[str], left: float = 0.7, top: float = 1.45, width: float = 11.9, height: float = 5.4, size: int = 18) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, line in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = f"• {line}"
        p.font.size = Pt(size)
        p.font.color.rgb = SLATE
        p.space_after = Pt(12)


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Title
    s1 = prs.slides.add_slide(blank)
    _style_bg(s1, NAVY)
    tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.7), Inches(11.5), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = "CoERS IIT Madras Road Safety Hackathon 2027  |  Theme 02"
    p0.font.size = Pt(18)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT
    p1 = tf.add_paragraph()
    p1.text = "VRU-Pulse"
    p1.font.size = Pt(54)
    p1.font.bold = True
    p1.font.color.rgb = WHITE
    p1.space_before = Pt(14)
    p2 = tf.add_paragraph()
    p2.text = "Proactive Two-Wheeler & Pedestrian Near-Miss, Night-Visibility & Crossing Risk Intelligence"
    p2.font.size = Pt(24)
    p2.font.color.rgb = RGBColor(203, 213, 225)
    p2.space_before = Pt(10)
    p3 = tf.add_paragraph()
    p3.text = "Software-Only Track  •  Pure Python + SQL + YOLOv8n + OpenCV"
    p3.font.size = Pt(16)
    p3.font.color.rgb = RGBColor(148, 163, 184)
    p3.space_before = Pt(28)

    # Slide 2: Novelty First
    s2 = prs.slides.add_slide(blank)
    _style_bg(s2, LIGHT_BG)
    _add_header(s2, "Novelty First: Why Existing Tools Miss Indian VRU Risk", "SLIDE 2 / 9")
    _add_bullets(s2, [
        "Lagging Crash Records (iRAD/Annual Reports): Wait for fatal crashes to accumulate before flagging dangerous crossings.",
        "Standard Helmet/ANPR AI: Punitive-only, ignore pedestrians, drop low-light frames silently, and miss close-passes.",
        "VRU-Pulse (Zero New Roadside Hardware): Converts existing CCTV, dashcam, or phone clips into proactive conflict + night-invisibility telemetry.",
        "Ground-Plane (y2) Depth Alignment Guard: Rejects foreground-to-background perspective false positives without 3D calibration.",
        "SQL Action Loop: Ranks top-risk crossings via vw_corridor_risk_summary and maps risk signatures to INR-costed fixes.",
    ], size=19)

    # Slide 3: Problem & Evidence
    s3 = prs.slides.add_slide(blank)
    _style_bg(s3, LIGHT_BG)
    _add_header(s3, "Problem & Evidence: Protecting India's Most Vulnerable Users", "SLIDE 3 / 9")
    _add_bullets(s3, [
        "CoERS 2024 National Statistics: Two-wheeler riders (46.2%) + pedestrians (20.6%) = over two-thirds of road deaths.",
        "High-Risk Demographic: Road users aged 18–45 account for 66.1% of fatalities across India.",
        "Ingested Real Open Data in SQLite: 9 public Indian crash/MoRTH CSVs (88 structured SQL rows), including state-wise non-helmet deaths and Tamil Nadu district two-wheeler fatalities.",
        "Target Scenario: Unlit peri-urban junctions, campus gates, and market roads (6 PM–11 PM) where oncoming glare hides pedestrians and heavy vehicles graze two-wheelers.",
    ], size=19)

    # Slide 4: Solution & Architecture
    s4 = prs.slides.add_slide(blank)
    _style_bg(s4, LIGHT_BG)
    _add_header(s4, "Solution Architecture: Python + SQL 5-View Platform", "SLIDE 4 / 9")
    _add_bullets(s4, [
        "1. Video & Visibility Engine (cv_analyzer.py + visibility.py): YOLOv8n + SimpleTrackAssigner + fine-tuned helmet_yolov8.pt detects 2W, pedestrians, & vehicles while scoring luminance, glare, and rain blur.",
        "2. Depth Guard & Meter Calibration (conflict_math.py + calibration.py): Ground-plane y2 guard, bicycle/motorcycle separation, and 4-point homography / vehicle-scale meter & km/h clearance estimation.",
        "3. Normalized SQLite Database (sql/schema.sql): 8 tables + 3 views (vw_corridor_risk_summary, vw_lighting_conflict_breakdown, vw_pilot_impact_comparison) integrating OSM crossings & Indian crash CSVs.",
        "4. 5-Tab Streamlit Dashboard (app.py): Hotspot Map, Video Analyzer (with Baseline vs Post-Intervention pilot tagging), Cost Planner & 1-Click Audit Export, Rule-02 Failure Audit, and Live SQL Console.",
    ], size=16)

    # Slide 5: Current Stage & Real Results + Keyframes
    s5 = prs.slides.add_slide(blank)
    _style_bg(s5, LIGHT_BG)
    _add_header(s5, "Working PoC & Rule-02 Honest Audit (Real Road Footage)", "SLIDE 5 / 9")
    kf1 = DATA_DIR / "outputs" / "session_17_keyframe_1_f246.jpg"
    kf2 = DATA_DIR / "outputs" / "session_13_keyframe_1_f556.jpg"
    if kf1.exists():
        s5.shapes.add_picture(str(kf1), Inches(0.6), Inches(1.35), width=Inches(5.8))
    if kf2.exists():
        s5.shapes.add_picture(str(kf2), Inches(6.85), Inches(1.35), width=Inches(5.8))
    _add_bullets(s5, [
        "Fine-Tuned Helmet Model (CC-BY-4.0, 171 Held-Out Crops): 92.07% Day acc (86.3% prec) & 93.67% Low-Light/Blur acc (91.1% prec) at 5.6 ms/crop vs. 59.9% / 0% heuristic precision; 16/16 pytest passing.",
        "Metric Video Proof & Rule-02 Honesty: yt_indian_footpath_road.mp4 logged 109 CV events (Close-Pass avg ~0.41m, Crossing avg ~0.92m @ 18.4 km/h); ambiguous dark/blurry crops abstain as 'Unknown' (<0.65 gate).",
    ], left=0.6, top=4.95, width=12.1, height=2.2, size=15)

    # Slide 6: Road Safety Impact
    s6 = prs.slides.add_slide(blank)
    _style_bg(s6, LIGHT_BG)
    _add_header(s6, "Measurable Road Safety Impact", "SLIDE 6 / 9")
    _add_bullets(s6, [
        "Proactive Risk Index (0–100): SQL view combines near-miss density, low-light exposure, historical 2W/pedestrian deaths, and missing streetlights/zebra crossings.",
        "Before-vs-After Evaluation: Authorities log video audits before and after installing lighting or tabletop crossings to quantify close-pass and conflict severity drops.",
        "Protects 18–45 Commuters & Pedestrians: Focuses limited municipal budgets on the top 10% highest-conflict junctions before crashes occur.",
    ], size=19)

    # Slide 7: Feasibility, Cost & Adoption
    s7 = prs.slides.add_slide(blank)
    _style_bg(s7, LIGHT_BG)
    _add_header(s7, "Feasibility, Unit Cost & Pilot Deployers", "SLIDE 7 / 9")
    _add_bullets(s7, [
        "Software Cost: ₹0 roadside hardware when reusing existing Smart City ICCC CCTV or smartphone dashcam surveys (~₹2,000–₹5,000/month cloud or existing municipal PC).",
        "Targeted Physical Interventions Ranked in SQL: Solar LED beacons & chevrons (₹35k, PWD/Municipal), Raised tabletop crossing + rumble strips (₹65k, NHAI/Municipal), 18–45 Campus helmet/visibility drives (₹15k, Police/Campus), Peak-hour CCTV monitoring (₹5k, ICCC).",
        "Offline-Capable: Runs locally with SQLite + cached yolov8n.pt weights (6.2 MB).",
    ], size=18)

    # Slide 8: Scalability Roadmap
    s8 = prs.slides.add_slide(blank)
    _style_bg(s8, LIGHT_BG)
    _add_header(s8, "Scalability Roadmap (Jan 2027 Onward)", "SLIDE 8 / 9")
    _add_bullets(s8, [
        "Phase 1 (Jan 2027): Field pilot across 5–10 high-risk crossings in Odisha/Tamil Nadu using existing CCTV & handheld road clips.",
        "Phase 2 (Q2 2027): Fine-tune custom YOLOv8 Indian helmet & night-pedestrian weights on IDD / Odisha datasets (drop-in models/helmet_yolov8.pt).",
        "Phase 3 (Statewide): Migrate SQLite schema to PostgreSQL/PostGIS and align export schemas with MoRTH/CoERS iRAD & eDAR workflows.",
    ], size=19)

    # Slide 9: Team & Credits
    s9 = prs.slides.add_slide(blank)
    _style_bg(s9, NAVY)
    _add_header(s9, "Solo Builder & Open-Source Attribution (Rule 01)", "SLIDE 9 / 9")
    _add_bullets(s9, [
        "Team: Solo Student Builder (End-to-End Python, SQL, Computer Vision & Streamlit UI).",
        "Models & Libraries: Ultralytics YOLOv8n + Custom Fine-Tuned YOLOv8n-cls Helmet Classifier (models/helmet_yolov8.pt), OpenCV, Streamlit, Folium, Plotly, SQLite, Pandas, Pytest.",
        "Open Data Credits: shravya11/bike-helmet-dataset (CC-BY-4.0), OpenStreetMap contributors (ODbL), Wikimedia Commons (CC0 Street in Mumbai), Intel IoT DevKit (Apache-2.0), public Indian/TN crash CSVs, and user test clip (Roam Frame).",
    ], size=18)
    for shape in s9.shapes:
        if shape.has_text_frame and shape.top > Inches(1.2):
            for p in shape.text_frame.paragraphs:
                p.font.color.rgb = RGBColor(226, 232, 240)

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_deck()
    print("Generated pitch deck:", out)
