"""Generate a modern dark-slate 9-slide CoERS 2027 PowerPoint pitch deck (.pptx)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from vru_pulse.config import DATA_DIR, ROOT_DIR

DOCS_DIR = ROOT_DIR / "docs"
OUTPUT_PPTX = DOCS_DIR / "VRU_Pulse_CoERS_2027_Pitch_Deck.pptx"

BG_DEEP = RGBColor(6, 11, 24)
CARD_DARK = RGBColor(13, 21, 40)
CARD_ALT = RGBColor(19, 31, 58)
BORDER_SLATE = RGBColor(51, 65, 85)
WHITE = RGBColor(248, 250, 252)
SLATE_LIGHT = RGBColor(203, 213, 225)
SLATE_MUTED = RGBColor(148, 163, 184)

CYAN = RGBColor(56, 189, 248)
AMBER = RGBColor(245, 158, 11)
EMERALD = RGBColor(16, 185, 129)
RED = RGBColor(239, 68, 68)


def _bg(slide, color: RGBColor = BG_DEEP) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _header(slide, title: str, eyebrow: str, slide_num: str) -> None:
    eye = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(9.5), Inches(0.32))
    ep = eye.text_frame.paragraphs[0]
    ep.text = eyebrow.upper()
    ep.font.size = Pt(11)
    ep.font.bold = True
    ep.font.color.rgb = AMBER

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.58), Inches(10.6), Inches(0.6))
    p = tb.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(27)
    p.font.bold = True
    p.font.color.rgb = WHITE

    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(11.35), Inches(0.44), Inches(1.35), Inches(0.38))
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_ALT
    pill.line.color.rgb = BORDER_SLATE
    pp = pill.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pp.text = slide_num
    pp.font.size = Pt(11)
    pp.font.bold = True
    pp.font.color.rgb = CYAN

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.22), Inches(12.03), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER_SLATE
    line.line.fill.background()


def _card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body_lines: list[str],
    accent: RGBColor = CYAN,
    big_stat: str | None = None,
    title_size: int = 16,
    body_size: int = 13,
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_DARK
    box.line.color.rgb = accent
    box.line.width = Pt(1.25)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.16), Inches(width - 0.44), Inches(height - 0.26))
    tf = tb.text_frame
    tf.word_wrap = True
    p_idx = 0

    if big_stat:
        ps = tf.paragraphs[0]
        ps.text = big_stat
        ps.font.size = Pt(32)
        ps.font.bold = True
        ps.font.color.rgb = accent
        ps.space_after = Pt(4)
        p_idx = 1

    pt = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
    pt.text = title
    pt.font.size = Pt(title_size)
    pt.font.bold = True
    pt.font.color.rgb = WHITE
    pt.space_after = Pt(6)

    for ln in body_lines:
        pb = tf.add_paragraph()
        pb.text = ln
        pb.font.size = Pt(body_size)
        pb.font.color.rgb = SLATE_LIGHT
        pb.space_after = Pt(5)


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1 — Hero Cover
    s1 = prs.slides.add_slide(blank)
    _bg(s1)
    tag = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.45), Inches(6.9), Inches(0.45))
    tag.fill.solid()
    tag.fill.fore_color.rgb = CARD_ALT
    tag.line.color.rgb = CYAN
    tp = tag.text_frame.paragraphs[0]
    tp.alignment = PP_ALIGN.CENTER
    tp.text = "CoERS IIT MADRAS 2027  ·  THEME 02  ·  SOFTWARE-ONLY TRACK"
    tp.font.size = Pt(13)
    tp.font.bold = True
    tp.font.color.rgb = CYAN

    ht = s1.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11.5), Inches(2.3))
    htf = ht.text_frame
    htf.word_wrap = True
    h1 = htf.paragraphs[0]
    h1.text = "VRU-Pulse"
    h1.font.size = Pt(62)
    h1.font.bold = True
    h1.font.color.rgb = WHITE
    h2 = htf.add_paragraph()
    h2.text = "The Safety Layer Navigation Maps Ignore — Vulnerable Road User Intelligence"
    h2.font.size = Pt(24)
    h2.font.bold = True
    h2.font.color.rgb = AMBER
    h2.space_before = Pt(8)
    h3 = htf.add_paragraph()
    h3.text = (
        "Turning existing dashcam & CCTV clips into evening Safe-Route warnings tonight "
        "and prioritized road fixes tomorrow — zero new roadside hardware."
    )
    h3.font.size = Pt(18)
    h3.font.color.rgb = SLATE_LIGHT
    h3.space_before = Pt(14)

    _card(s1, 0.9, 5.15, 3.65, 1.55, "Helmet AI Accuracy", ["171 CC-BY-4.0 crops · 5.6 ms/crop"], EMERALD, "92.1% / 93.7%")
    _card(s1, 4.85, 5.15, 3.65, 1.55, "Live Safe-Route Gain", ["NH-16 Rasulgarh Bypass vs Fastest"], CYAN, "+54.9 Safety")
    _card(s1, 8.8, 5.15, 3.65, 1.55, "New Roadside Cost", ["Pure Python + SQL + OSRM/OSM"], AMBER, "₹0 Hardware")

    # SLIDE 2 — Novelty First: Why Existing Tools Miss the Moment
    s2 = prs.slides.add_slide(blank)
    _bg(s2)
    _header(s2, "Why Existing Tools Fail Riders & Pedestrians After 6 PM", "Novelty First · CoERS Theme 02", "SLIDE 2 / 9")
    _card(
        s2, 0.65, 1.55, 3.8, 5.25,
        "Standard Maps (Google / Car Nav)",
        [
            "• Optimizes strictly for vehicle travel time.",
            "• Marks fast, unlit 4-lane highways as BRIGHT GREEN after dark.",
            "• Blind to <0.5m two-wheeler close-passes, headlight glare, and missing zebra crossings.",
        ],
        RED, "Speed Only", 18, 14
    )
    _card(
        s2, 4.75, 1.55, 3.8, 5.25,
        "Standard Helmet / Crash Maps",
        [
            "• Crash GIS waits until deaths enter annual reports (iRAD/eDAR).",
            "• Punitive helmet challan AI ignores close-passes and pedestrians.",
            "• Silently guesses blindly when night glare blinds cameras.",
        ],
        AMBER, "Lagging / Narrow", 18, 14
    )
    _card(
        s2, 8.85, 1.55, 3.8, 5.25,
        "VRU-Pulse (Direction A Loop)",
        [
            "• Extracts real close-pass gaps (m), speed (km/h), & glare from existing clips.",
            "• Immediately feeds Live Safe-Route Shield to steer riders away tonight.",
            "• Abstains honestly as 'Unknown' (<0.65 gate) and ranks ₹5k–₹65k permanent fixes.",
        ],
        EMERALD, "Active Shield", 18, 14
    )

    # SLIDE 3 — Problem & Empirical National Evidence
    s3 = prs.slides.add_slide(blank)
    _bg(s3)
    _header(s3, "Evidence: Protecting Two-Wheelers & Pedestrians in India", "Problem Magnitude · Data Grounded", "SLIDE 3 / 9")
    _card(s3, 0.65, 1.55, 5.85, 2.35, "Vulnerable Road User Share", ["Two-wheeler riders (46.2%) + Pedestrians (20.6%) across CoERS 2024 national stats."], AMBER, "> 2/3 Fatalities")
    _card(s3, 6.8, 1.55, 5.85, 2.35, "Young Commuter Demographic", ["Road users aged 18–45 bear 66.1% of fatal road trauma (college riders, gig workers)."], RED, "66.1% Aged 18–45")
    _card(
        s3, 0.65, 4.15, 5.85, 2.65,
        "MoRTH Time & Weather Lethality Proof (data/raw/)",
        [
            "• 6 PM – 9 PM (18–21 hrs) is the deadliest window: 85,686 crashes (1.24× daytime 3h avg).",
            "• Fog / Low-Visibility crash lethality reaches 41.10% vs 30.19% clear (1.361× deadlier).",
            "• Empirically calibrates Safe-Route night penalty directly from public Indian crash CSVs.",
        ],
        CYAN, "1.36× Night Risk"
    )
    _card(
        s3, 6.8, 4.15, 5.85, 2.65,
        "Why Unlit Arterials Need Immediate Routing Protection",
        [
            "• Real Indian CSV records confirm 35,975 annual non-helmet deaths (21,095 riders + 14,880 pillions).",
            "• Waiting 12 months for PWD streetlight tenders leaves riders unprotected tonight.",
            "• Live Safe-Route warnings act as a free helping hand before physical upgrades arrive.",
        ],
        EMERALD, "35,975 Lives/Yr"
    )

    # SLIDE 4 — Direction A Hero: Live Safe-Route Shield
    s4 = prs.slides.add_slide(blank)
    _bg(s4)
    _header(s4, "Live Safe-Route Shield: Real OpenStreetMap Route Proof", "Direction A · Helping Riders Tonight", "SLIDE 4 / 9")
    _card(
        s4, 0.65, 1.55, 6.1, 2.55,
        "Standard Maps Fastest Route · Bhubaneswar (NH-16)",
        [
            "• 8.8 min · 6.59 km — marked Green for cars, but passes unlit NH-16 Rasulgarh.",
            "• Intersects 109 CV detections, blinding glare, & 78 near-misses.",
            "• Result: High Dusk/Night Risk (Looks Fast, Deadliest for 2W).",
        ],
        RED, "Safety 41.1 / 100"
    )
    _card(
        s4, 6.95, 1.55, 5.7, 2.55,
        "VRU-Pulse Safe Route · Inner Bypass (OSRM)",
        [
            "• 13.8 min · 8.47 km (+5.0 min) — real drivable Mancheswar road via OSRM.",
            "• Avoids NH-16 glare pinch-point cleanly (+54.9 safety score gain).",
            "• Single-highway stretches (Pipili NH-316) switch to 300m Spoken Cautions.",
        ],
        EMERALD, "Safety 96.0 / 100"
    )
    _card(
        s4, 0.65, 4.35, 12.0, 2.45,
        "Verified Across 4 Indian Corridors (Live OSRM + SQLite Hazard Scoring)",
        [
            "• Bengaluru Silk Board ORR: Identifies inner bypass (96.0/100 in 7.2 min) over cutting 24m across Silk Board (16.0/100 in 7.3 min).",
            "• Chennai IITM Taramani Link: Alternate corridor boosts safety from 79.7 to 96.0/100 for just +0.3 min (9.8 vs 10.1 min).",
            "• Uses OpenStreetMap OSRM geometry cached in data/routes_cache.json for zero-lag offline + online reliability.",
        ],
        CYAN, None, 17, 14
    )

    # SLIDE 5 — Working CV Proof & Real Keyframes
    s5 = prs.slides.add_slide(blank)
    _bg(s5)
    _header(s5, "Computer Vision Proof & Ground-Plane Physics (Real Footage)", "Working PoC · Rule-02 Audit", "SLIDE 5 / 9")
    kf1 = DATA_DIR / "outputs" / "session_17_keyframe_1_f246.jpg"
    kf2 = DATA_DIR / "outputs" / "session_13_keyframe_1_f556.jpg"
    if kf1.exists():
        s5.shapes.add_picture(str(kf1), Inches(0.65), Inches(1.45), width=Inches(5.85))
    if kf2.exists():
        s5.shapes.add_picture(str(kf2), Inches(6.82), Inches(1.45), width=Inches(5.85))
    _card(
        s5, 0.65, 4.95, 5.85, 1.95,
        "yt_indian_footpath_road.mp4 (Session #17)",
        [
            "• 220 frames analyzed -> 109 real CV_VIDEO events logged (102.9 ms CPU).",
            "• 47 No-Helmet flags, 34 Crossing-Conflicts (0.92m @ 18.4 km/h), 19 Close-Passes (avg 0.41m).",
        ],
        CYAN, None, 15, 13
    )
    _card(
        s5, 6.82, 4.95, 5.85, 1.95,
        "Depth Guard, Bicycle Separation & Custom Indian Schema",
        [
            "• Ground-plane (y2) depth guard rejects footbridge-to-road false alarms (Mumbai CC0 clip).",
            "• intel_person_bicycle_car.mp4 -> 0 false helmet alerts on bicycles; supports IDD autorickshaw.",
        ],
        EMERALD, None, 15, 13
    )

    # SLIDE 6 — Honest Accuracy & Rule-02 Failure Bounds
    s6 = prs.slides.add_slide(blank)
    _bg(s6)
    _header(s6, "Measured Helmet AI Benchmarks & Honest Failure Bounds", "CoERS Rule 02 Compliance", "SLIDE 6 / 9")
    _card(s6, 0.65, 1.55, 3.8, 2.35, "Daylight Held-Out Crops", ["86.27% precision · 88.00% recall", "vs 59.87% / 38.81% heuristic · 5.64 ms"], EMERALD, "92.07% Acc")
    _card(s6, 4.75, 1.55, 3.8, 2.35, "Low-Light / Dusk-Blur Crops", ["91.11% precision · 92.40% coverage", "vs 0.0% heuristic precision · 5.57 ms"], CYAN, "93.67% Acc")
    _card(s6, 8.85, 1.55, 3.8, 2.35, "Honest Abstention Gate", ["Ambiguous dark/tiny (<18px) head crops", "report Unknown instead of false challans"], AMBER, "Unknown <0.65")
    _card(
        s6, 0.65, 4.15, 12.0, 2.65,
        "Explicitly Documented Computer Vision Limitations (Zero Overclaiming)",
        [
            "1. Unshielded Headlight Bloom (>240 intensity): Saturates adjacent dark-clothed pedestrians, reducing night COCO person recall.",
            "2. Severe Rain / Motion Blur (Laplacian < 45): Softens box boundaries; stress-tested in Tab 4 (2.89–3.09 ms/frame visibility latency).",
            "3. Monocular Scale & Missing Indian Classes: Auto-scale uses 3.5m IRC lane width; full auto_rickshaw detection requires GPU training (Colab notebook ready).",
        ],
        RED, None, 17, 14
    )

    # SLIDE 7 — Architecture & 4-Tab User Flow
    s7 = prs.slides.add_slide(blank)
    _bg(s7)
    _header(s7, "End-to-End Architecture: Pure Python + SQLite + Streamlit", "Technical Soundness · 19/19 Tests", "SLIDE 7 / 9")
    _card(s7, 0.65, 1.65, 2.8, 4.85, "1. Video AI Core", ["• YOLOv8n + SimpleTrackAssigner", "• Fine-tuned YOLOv8n-cls", "• 4-Pt Homography & 3.5m Scale", "• Luminance, Glare & Blur"], CYAN, "STEP 01")
    _card(s7, 3.72, 1.65, 2.8, 4.85, "2. Safe-Route Engine", ["• Real OSRM Road Polylines", "• Cached OSM Offline Fallback", "• MoRTH 1.36× Dark Weights", "• 300m Blind-Spot Advisories"], EMERALD, "STEP 02")
    _card(s7, 6.79, 1.65, 2.8, 4.85, "3. SQLite Telemetry", ["• 8 Normalized Tables", "• 3 Risk & Impact SQL Views", "• 88 Crash CSV Rows + OSM", "• Baseline vs Post Audit .md"], AMBER, "STEP 03")
    _card(s7, 9.86, 1.65, 2.82, 4.85, "4. Modern 4-Tab UI", ["• 1. Analyze Road Video", "• 2. Live Safe-Route Shield", "• 3. Fixes, Impact & Map", "• 4. AI Limits & SQL Audit"], WHITE, "STEP 04")

    # SLIDE 8 — Before/After Impact, Deployers & Scalability
    s8 = prs.slides.add_slide(blank)
    _bg(s8)
    _header(s8, "Pilot Proof, Zero-Wait Impact & Scalability Roadmap", "Feasibility · Rule 04 Deployers", "SLIDE 8 / 9")
    _card(
        s8, 0.65, 1.55, 5.85, 2.55,
        "Live SQL Pilot Comparison (CORR_OD_NH16)",
        [
            "• Baseline (Session 17 + seed): 159 events (0.51 / 100 frames).",
            "• Post-Intervention (Session 22): 0 conflicts (0.00 / 100f) -> -100.0% rate drop.",
            "• Exports Engineering Audit + 18–45 Campus Behavioral Brief (.md).",
        ],
        EMERALD, "-100.0% Rate"
    )
    _card(
        s8, 6.8, 1.55, 5.85, 2.55,
        "Deployers & Low-Cost Upgrade Ranking",
        [
            "• Commuters & Delivery Fleets (₹0 tonight via Safe-Route Shield).",
            "• Smart City ICCC / Traffic Police (₹5k peak monitoring; ₹15k campus drives).",
            "• PWD / Municipal / NHAI (₹35k solar beacons; ₹65k tabletop crossings).",
        ],
        AMBER, "₹0 to ₹65k"
    )
    _card(
        s8, 0.65, 4.35, 3.8, 2.45,
        "Phase 1 · Jan 2027",
        ["Pilot on 5–10 high-risk Odisha / Chennai junctions using campus bus & ICCC CCTV clips."],
        CYAN, "5–10 Crossings"
    )
    _card(
        s8, 4.75, 4.35, 3.8, 2.45,
        "Phase 2 · Q2 2027",
        ["Train Colab T4 multi-class IDD weights (autorickshaw, rider) into models/indian_vru_yolov8.pt."],
        EMERALD, "Full Indian CV"
    )
    _card(
        s8, 8.85, 4.35, 3.8, 2.45,
        "Phase 3 · Statewide",
        ["PostgreSQL + PostGIS corridor feeds integrated with MoRTH/CoERS iRAD & Sanjaya."],
        AMBER, "iRAD Sync"
    )

    # SLIDE 9 — Team & Rule-01 Attribution
    s9 = prs.slides.add_slide(blank)
    _bg(s9)
    _header(s9, "Solo Builder, Open-Source Stack & Rule-01 Credits", "Verification & Attribution", "SLIDE 9 / 9")
    _card(
        s9, 0.65, 1.6, 5.85, 5.05,
        "Verified Engineering & Reproducibility",
        [
            "• Builder: Solo Student Developer (Python + SQL + Computer Vision + Remotion).",
            "• Automated Quality: 19 / 19 pytest passing + Streamlit AppTest clean (0 exceptions).",
            "• Offline Ready: Runs locally on CPU via uv / .venv with cached SQLite, OSRM routes & YOLO weights.",
            "• GitHub Repo: github.com/akssraw/vru-pulse-coers-2027",
        ],
        CYAN, "19 / 19 Tests"
    )
    _card(
        s9, 6.8, 1.6, 5.85, 5.05,
        "Mandatory Rule-01 Open Data & License Credits",
        [
            "• Models & Libraries: Ultralytics YOLOv8n & YOLOv8n-cls, OpenCV, Streamlit, Folium, Plotly, SQLite, Pytest.",
            "• Helmet Dataset: shravya11/bike-helmet-dataset (CC-BY-4.0).",
            "• Maps & Routing: OpenStreetMap contributors (ODbL) & OSRM public routing.",
            "• Public Crash Stats: MoRTH 2017 & Tamil Nadu Police open CSVs (data/raw/).",
            "• Sample Clips: Wikimedia Commons Street_in_Mumbai_01 (CC0), Intel IoT DevKit (Apache-2.0), Roam Frame clip.",
        ],
        EMERALD, "100% Credited"
    )

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_deck()
    print("Generated modernized pitch deck:", out)
