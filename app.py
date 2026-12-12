"""VRU-Pulse: User-First Road Safety Intelligence Dashboard (CoERS 2027 Theme 02)."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from vru_pulse.calibration import HomographyCalibrator
from vru_pulse.config import CUSTOM_HELMET_MODEL_PATH, DATA_DIR, DB_PATH, MODELS_DIR, VIDEOS_DIR

_yolo_cfg = MODELS_DIR / ".ultralytics"
_yolo_cfg.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_yolo_cfg))

import folium
from branca.element import Element
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from vru_pulse.cv_analyzer import analyze_video_file
from vru_pulse.database import DatabaseManager
from vru_pulse.routing import CORRIDOR_TRIP_PRESETS, evaluate_trip_safety
from vru_pulse.seed_data import seed_initial_database
from vru_pulse.simulator import generate_visibility_stress_frames, run_synthetic_scenario
from vru_pulse.ui_theme import (
    inject_modern_theme,
    render_hero_header,
    render_kpi_card,
    render_section_header,
    style_plotly_dark,
)
from vru_pulse.visibility import analyze_frame_visibility

st.set_page_config(
    page_title="VRU-Pulse | CoERS Theme 02 Safety Intelligence",
    page_icon="🛵",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_modern_theme()


@st.cache_resource
def get_db() -> DatabaseManager:
    """Initialize DB manager once and ensure starter schema/seed data exist."""
    db = DatabaseManager(DB_PATH)
    if not DB_PATH.exists():
        seed_initial_database(db, reset=True)
    else:
        db.init_db(reset=False)
    return db


def _risk_hex(score: float) -> str:
    if score >= 70.0:
        return "#EF4444"
    if score >= 45.0:
        return "#F59E0B"
    return "#10B981"


def _apply_dark_leaflet_css(fmap: folium.Map) -> None:
    """Style Folium OpenStreetMap tiles, controls, and attribution in dark slate."""
    fmap.get_root().header.add_child(
        Element(
            "<style>"
            ".leaflet-container{background:#060B18 !important;}"
            ".leaflet-tile-pane{filter:invert(94%) hue-rotate(180deg) brightness(94%) contrast(90%) saturate(80%);}"
            ".leaflet-bar a{background:#0D1528 !important;color:#F1F5F9 !important;border-color:rgba(148,163,184,0.28) !important;}"
            ".leaflet-bar a:hover{background:#162447 !important;color:#38BDF8 !important;}"
            ".leaflet-control-attribution{background:rgba(6,11,24,0.8) !important;color:#94A3B8 !important;}"
            ".leaflet-control-attribution a{color:#38BDF8 !important;}"
            "</style>"
        )
    )


def _why_flagged_summary(row: pd.Series) -> str:
    """Translate raw risk indicators into a concise plain-English reason."""
    reasons: list[str] = []
    if int(row.get("has_streetlights", 1)) == 0 or int(row.get("low_light_events", 0)) >= 5:
        reasons.append("Unlit")
    if int(row.get("has_zebra_crossing", 1)) == 0:
        reasons.append("No Zebra")
    if int(row.get("near_miss_count", 0)) >= 10:
        reasons.append(f"{int(row['near_miss_count'])} Near-Miss")
    if int(row.get("no_helmet_count", 0)) >= 5:
        reasons.append(f"{int(row['no_helmet_count'])} No-Helmet")
    return " · ".join(reasons[:2]) if reasons else "Monitoring"


def _latest_output_keyframes(session_id: int | None = None, limit: int = 2) -> list[Path]:
    out_dir = DATA_DIR / "outputs"
    if not out_dir.exists():
        return []
    pattern = f"session_{session_id}_keyframe_*.jpg" if session_id is not None else "session_*_keyframe_*.jpg"
    kfs = sorted(out_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    if not kfs and session_id is not None:
        kfs = sorted(out_dir.glob("session_*_keyframe_*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    return kfs[:limit]


def _render_sidebar(db: DatabaseManager, corridors_df: pd.DataFrame) -> dict[str, int]:
    st.sidebar.markdown(
        '<div style="padding:4px 0 10px 0;">'
        '<div style="font-family:JetBrains Mono,monospace;font-size:0.72rem;color:#38BDF8;font-weight:700;letter-spacing:0.1em;">COERS 2027 · THEME 02</div>'
        '<div style="font-size:1.35rem;font-weight:800;color:#F8FAFC;margin-top:2px;">VRU-Pulse</div>'
        '<div style="font-size:0.82rem;color:#94A3B8;">Two-Wheelers &amp; Pedestrians</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.sidebar.markdown(
        '<div class="vru-info-panel">'
        '<div style="font-size:0.74rem;font-weight:700;color:#38BDF8;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">How It Works (3 Steps)</div>'
        '<div style="color:#CBD5E1;font-size:0.84rem;line-height:1.55;">'
        '<b>1.</b> Spot close-passes &amp; dark glare in video<br>'
        '<b>2.</b> Route riders around blind spots <b>tonight</b><br>'
        '<b>3.</b> Prove fixes &amp; prioritize junctions'
        '</div></div>',
        unsafe_allow_html=True,
    )

    mode_counts = db.fetch_all(
        "SELECT source_mode, COUNT(*) AS cnt FROM vru_events GROUP BY source_mode;"
    )
    count_map = {r["source_mode"]: int(r["cnt"]) for r in mode_counts}

    st.sidebar.markdown(
        '<div class="vru-info-panel">'
        '<div style="font-size:0.74rem;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px;">Logged Telemetry (Rule 01)</div>'
        f'<div style="display:flex;justify-content:space-between;margin-bottom:4px;"><span style="color:#CBD5E1;font-size:0.86rem;">Real Video Detections</span>'
        f'<span style="font-family:JetBrains Mono,monospace;color:#34D399;font-weight:700;">{count_map.get("CV_VIDEO", 0)}</span></div>'
        f'<div style="display:flex;justify-content:space-between;"><span style="color:#CBD5E1;font-size:0.86rem;">Demo Seed Events</span>'
        f'<span style="font-family:JetBrains Mono,monospace;color:#FBBF24;font-weight:700;">{count_map.get("SYNTHETIC_DEMO", 0)}</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.sidebar.divider()
    with st.sidebar.expander("🛠️ Demo & Reset Tools", expanded=False):
        st.caption("Optional tools for testing scenarios or resetting starter data.")
        if not corridors_df.empty:
            corr_options = {
                f"{row['corridor_id']} - {row['name']}": row["corridor_id"]
                for _, row in corridors_df.iterrows()
            }
            selected_label = st.selectbox("Target Corridor", list(corr_options.keys()))
            scenario = st.selectbox(
                "Scenario Profile",
                ["Night Unlit Market Crossing", "Day Campus Rush", "Rainy Highway Shoulder"],
            )
            if st.button("Add Demo Scenario", width="stretch"):
                added = run_synthetic_scenario(db, corr_options[selected_label], scenario_name=scenario)
                st.success(f"Logged {added} SYNTHETIC_DEMO events.")
                st.rerun()

        if st.button("Reset DB to Starter Seed", width="stretch"):
            seed_initial_database(db, reset=True)
            st.success("Database reset to starter seed.")
            st.rerun()

    return count_map


def _render_latest_video_findings(db: DatabaseManager) -> None:
    """Show plain-English findings and real bounding-box screenshots from the latest CV video scan."""
    latest = db.fetch_all(
        """
        SELECT s.session_id, s.corridor_id, c.name AS corridor_name, s.source_name,
               s.pilot_phase, s.lighting_condition, s.frames_analyzed,
               s.avg_luminance, s.visibility_rating
        FROM analysis_sessions s
        JOIN corridors c ON s.corridor_id = c.corridor_id
        WHERE s.source_mode = 'CV_VIDEO'
        ORDER BY (SELECT COUNT(*) FROM vru_events e WHERE e.session_id = s.session_id) > 0 DESC,
                 s.session_id DESC
        LIMIT 1;
        """
    )
    if not latest:
        return

    sess = latest[0]
    stats = db.fetch_all(
        """
        SELECT
            COUNT(*) AS total_ev,
            SUM(CASE WHEN conflict_type = 'No-Helmet-Preview' THEN 1 ELSE 0 END) AS no_helmet,
            SUM(CASE WHEN conflict_type = 'Close-Pass' THEN 1 ELSE 0 END) AS close_pass,
            SUM(CASE WHEN conflict_type = 'Crossing-Conflict' THEN 1 ELSE 0 END) AS crossing,
            AVG(CASE WHEN conflict_type = 'Close-Pass' AND clearance_m > 0 THEN clearance_m END) AS avg_close_m,
            MIN(CASE WHEN clearance_m > 0 THEN clearance_m END) AS min_clear_m
        FROM vru_events
        WHERE session_id = ?;
        """,
        (sess["session_id"],),
    )[0]

    gap_val = stats["avg_close_m"] if stats["avg_close_m"] is not None else stats["min_clear_m"]
    avg_gap = f"{float(gap_val):.2f} m" if gap_val is not None else "Safe / N/A"
    st.markdown(
        '<div class="vru-info-panel" style="border-left:3px solid #38BDF8;margin-top:8px;">'
        f'<div style="font-size:0.78rem;font-weight:700;color:#38BDF8;text-transform:uppercase;letter-spacing:0.08em;">Latest Analyzed Clip · Session #{sess["session_id"]} ({sess["source_name"]})</div>'
        f'<div style="color:#CBD5E1;font-size:0.9rem;margin-top:4px;">Location: <b>{sess["corridor_name"]}</b> · Tag: <code>{sess["pilot_phase"]}</code> · Visibility: <b>{sess["lighting_condition"]}</b> ({sess["visibility_rating"]})</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        render_kpi_card("Safety Events Found", f"{int(stats['total_ev'] or 0)}", f"Across {sess['frames_analyzed']} analyzed frames", "#38BDF8"),
        unsafe_allow_html=True,
    )
    k2.markdown(
        render_kpi_card("Avg Close-Pass Gap", avg_gap, "Metric road-plane clearance", "#EF4444" if gap_val else "#10B981"),
        unsafe_allow_html=True,
    )
    k3.markdown(
        render_kpi_card("Crossing Conflicts", f"{int(stats['crossing'] or 0)}", "Pedestrian vs vehicle cut-ins", "#F59E0B"),
        unsafe_allow_html=True,
    )
    k4.markdown(
        render_kpi_card("No-Helmet Flags", f"{int(stats['no_helmet'] or 0)}", "92.1% Day / 93.7% Night AI", "#10B981"),
        unsafe_allow_html=True,
    )

    recent_kfs = _latest_output_keyframes(session_id=int(sess["session_id"]), limit=2)
    if recent_kfs:
        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        st.markdown("**Real AI Detection Screenshots (Close-Passes, Pedestrians & Helmets)**")
        kf_cols = st.columns(len(recent_kfs))
        for idx, kf in enumerate(recent_kfs):
            kf_cols[idx].image(str(kf), caption=f"Annotated Frame · {kf.name}", width="stretch")

    st.markdown(
        f'<div class="vru-info-panel" style="border-left:3px solid #10B981;margin-top:8px;">'
        f'<span style="color:#6EE7B7;font-weight:700;">Live Safety Layer Updated:</span> '
        f'<span style="color:#CBD5E1;">Detections for <b>{sess["corridor_name"]}</b> now feed directly into <b>Tab 2 (Live Safe-Route Shield)</b> to warn evening riders &amp; pedestrians ahead of this blind spot.</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_video_analyzer_tab(db: DatabaseManager, corridors_df: pd.DataFrame) -> None:
    render_section_header("1. Analyze a Road, Dashcam, or CCTV Video", "STEP 1 · COMPUTER VISION CORE")
    st.markdown(
        '<div class="vru-info-panel">'
        'Upload any road clip or pick a sample clip below. The AI automatically detects <b>two-wheelers, pedestrians, close-pass gaps (in meters), helmet compliance, and night/glare blind spots</b>—then saves findings to guide fixes in Step 2.'
        '</div>',
        unsafe_allow_html=True,
    )

    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    local_videos = sorted(
        [p for p in VIDEOS_DIR.glob("*") if p.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv", ".webm"}]
    )

    corr_map = {
        f"{r['name']} ({r['corridor_id']})": r["corridor_id"]
        for _, r in corridors_df.iterrows()
    }

    col_left, col_right = st.columns([1.2, 1.0])
    with col_left:
        chosen_corr_label = st.selectbox("1. Which road junction is this video from?", list(corr_map.keys()))
        selected_local = st.selectbox(
            "2. Pick a ready road clip (`data/videos/`)",
            ["(None)"] + [p.name for p in local_videos],
        )
    with col_right:
        pilot_phase = st.selectbox(
            "3. When was this recorded? (Before vs. After Fix)",
            ["Baseline", "Post-Intervention", "Monitoring"],
        )
        uploaded = st.file_uploader(
            "Or upload your own CCTV / phone clip (.mp4, .webm, .avi, .mov)",
            type=["mp4", "webm", "avi", "mov"],
        )

    # Keep technical calibration/sampling controls neatly collapsed for normal users
    frame_stride = 3
    max_frames = 120
    roi_y_min_pct, roi_y_max_pct = 8, 98
    cal_choice = "Auto-Scale (3.5m IRC Lane)"
    homography_obj: HomographyCalibrator | None = None

    with st.expander("⚙️ Advanced Camera & Sampling Settings (Optional)", expanded=False):
        c_adv1, c_adv2, c_adv3 = st.columns(3)
        frame_stride = c_adv1.slider("Process Every Nth Frame", min_value=1, max_value=10, value=3)
        max_frames = c_adv2.slider("Max Processed Frames", min_value=20, max_value=400, value=120, step=20)
        cal_choice = c_adv3.selectbox(
            "Distance Calibration Mode",
            ["Auto-Scale (3.5m IRC Lane)", "4-Point Road Homography"],
        )
        roi_y_min_pct, roi_y_max_pct = st.slider(
            "Road Surface Vertical ROI (% height — excludes overhead footbridges/sky)",
            min_value=0,
            max_value=100,
            value=(8, 98),
        )
        if cal_choice == "4-Point Road Homography":
            pts_text = st.text_input(
                "4 clockwise pixel points (x1,y1; x2,y2; x3,y3; x4,y4)",
                value="220,300; 440,300; 580,460; 80,460",
            )
            cw_col, cl_col = st.columns(2)
            lane_w = cw_col.number_input("Physical Lane Width (m)", min_value=1.5, max_value=15.0, value=3.5)
            lane_l = cl_col.number_input("Physical Stretch Length (m)", min_value=2.0, max_value=40.0, value=10.0)
            try:
                parsed_pts = [
                    tuple(float(v.strip()) for v in pair.split(","))
                    for pair in pts_text.split(";")
                    if pair.strip()
                ]
                if len(parsed_pts) == 4 and all(len(p) == 2 for p in parsed_pts):
                    homography_obj = HomographyCalibrator.from_correspondences(
                        parsed_pts, lane_width_m=float(lane_w), stretch_length_m=float(lane_l)
                    )
            except Exception as exc:
                st.warning(f"Invalid homography points ({exc}); falling back to Auto-Scale.")

    if st.button("Analyze Road Video", type="primary"):
        target_path: Path | None = None
        cleanup_temp = False

        if uploaded is not None:
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded.name).suffix) as tmp:
                tmp.write(uploaded.read())
                target_path = Path(tmp.name)
            cleanup_temp = True
        elif selected_local != "(None)":
            target_path = VIDEOS_DIR / selected_local

        if target_path is None:
            st.warning("Please pick a ready video clip or upload your own road video first.")
        else:
            with st.spinner("Detecting two-wheelers, pedestrians, close-passes (m), helmets & road lighting..."):
                try:
                    result = analyze_video_file(
                        video_path=target_path,
                        corridor_id=corr_map[chosen_corr_label],
                        db=db,
                        frame_stride=frame_stride,
                        max_frames=max_frames,
                        roi_y_min_norm=roi_y_min_pct / 100.0,
                        roi_y_max_norm=roi_y_max_pct / 100.0,
                        pilot_phase=pilot_phase,
                        homography=homography_obj,
                        calibration_mode=cal_choice,
                    )
                    st.success(
                        f"Analysis Complete (Session #{result.session_id}): {result.frames_analyzed} frames checked "
                        f"({result.avg_latency_ms} ms/frame), {result.events_logged} risk events logged. "
                        f"Lighting: {result.dominant_lighting} ({result.visibility_rating})."
                    )
                    st.rerun()
                finally:
                    if cleanup_temp and target_path.exists():
                        target_path.unlink(missing_ok=True)

    _render_latest_video_findings(db)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    st.markdown("**Video Scan History**")
    sessions_df = db.fetch_df(
        """
        SELECT s.session_id, c.name AS junction_name, s.source_name, s.source_mode,
               s.pilot_phase, s.lighting_condition, s.frames_analyzed,
               s.avg_luminance, s.visibility_rating
        FROM analysis_sessions s
        JOIN corridors c ON s.corridor_id = c.corridor_id
        ORDER BY s.session_id DESC
        LIMIT 12;
        """
    )
    st.dataframe(
        sessions_df,
        width="stretch",
        hide_index=True,
        column_config={
            "session_id": st.column_config.NumberColumn("#", width="small"),
            "junction_name": st.column_config.TextColumn("Junction"),
            "source_name": st.column_config.TextColumn("Video File"),
            "source_mode": st.column_config.TextColumn("Source"),
            "pilot_phase": st.column_config.TextColumn("Phase"),
            "lighting_condition": st.column_config.TextColumn("Light"),
            "frames_analyzed": st.column_config.NumberColumn("Frames"),
            "avg_luminance": st.column_config.NumberColumn("Brightness", format="%.1f"),
            "visibility_rating": st.column_config.TextColumn("Visibility"),
        },
    )


def _render_safe_route_tab(db: DatabaseManager, summary_df: pd.DataFrame) -> None:
    render_section_header(
        "2. The Safety Layer Navigation Maps Ignore",
        "STEP 2 · LIVE VRU SAFE-ROUTE SHIELD",
    )
    st.markdown(
        '<div class="vru-info-panel" style="border-left:3px solid #38BDF8;">'
        'Standard maps judge roads only by <b>car speed</b>—marking fast, unlit highways <b>Green</b> even when night glare and '
        '<code>&lt;0.5m</code> close-passes make them deadly for two-wheelers and pedestrians. '
        '<b>VRU-Pulse</b> turns real camera telemetry into safer routes and <b>300m blind-spot cautions tonight</b>.'
        '</div>',
        unsafe_allow_html=True,
    )

    if summary_df.empty:
        st.warning("No corridor risk telemetry available yet.")
        return

    preset_labels = {p.label: k for k, p in CORRIDOR_TRIP_PRESETS.items()}
    c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([1.45, 0.85, 1.0])
    chosen_preset_label = c_ctrl1.selectbox("Trip Corridor / City", list(preset_labels.keys()))
    user_type = c_ctrl2.selectbox("Commuter Profile", ["Two-Wheeler Rider", "Pedestrian"])
    time_window = c_ctrl3.selectbox(
        "Travel Window",
        ["Evening / Night (6 PM – 11 PM)", "Daytime Clear"],
    )

    preset = CORRIDOR_TRIP_PRESETS[preset_labels[chosen_preset_label]]
    origin, dest, bypass_via = preset.origin, preset.destination, preset.bypass_via
    cache_key: str | None = preset.preset_id

    with st.expander("📍 Custom Origin / Destination Coordinates (Optional)", expanded=False):
        use_custom = st.checkbox("Override preset with custom start & end coordinates", value=False)
        cc1, cc2, cc3, cc4 = st.columns(4)
        c_olat = cc1.number_input("Start Lat", value=float(origin[0]), format="%.4f")
        c_olon = cc2.number_input("Start Lon", value=float(origin[1]), format="%.4f")
        c_dlat = cc3.number_input("End Lat", value=float(dest[0]), format="%.4f")
        c_dlon = cc4.number_input("End Lon", value=float(dest[1]), format="%.4f")
        if use_custom:
            origin = (float(c_olat), float(c_olon))
            dest = (float(c_dlat), float(c_dlon))
            bypass_via = None
            cache_key = None

    cv_rows = db.fetch_all(
        "SELECT corridor_id, COUNT(*) AS cnt FROM vru_events WHERE source_mode = 'CV_VIDEO' GROUP BY corridor_id;"
    )
    cv_counts = {str(r["corridor_id"]): int(r["cnt"]) for r in cv_rows}

    routes = evaluate_trip_safety(
        origin=origin,
        destination=dest,
        corridors_df=summary_df,
        time_window=time_window,
        user_type=user_type,
        bypass_via=bypass_via,
        hazard_radius_m=preset.hazard_radius_m,
        cache_key=cache_key,
        cv_counts_by_corridor=cv_counts,
        allow_network=True,
    )

    if not routes:
        st.warning("Could not evaluate routes for the selected coordinates.")
        return

    fastest = next((r for r in routes if r.is_fastest), routes[0])
    safest = next((r for r in routes if r.is_recommended_safe), routes[0])

    # Comparison KPI row
    if len(routes) >= 2 and safest.route_index != fastest.route_index:
        eta_diff = round(safest.eta_min - fastest.eta_min, 1)
        safety_gain = round(safest.vru_safety_score - fastest.vru_safety_score, 1)
        col_fast, col_safe = st.columns(2)
        with col_fast:
            fast_color = "#EF4444" if fastest.looks_fast_but_deadly else "#F59E0B"
            fast_hint = (
                f"Standard Maps = Green · Passes {len(fastest.hazard_hits)} high-risk zone(s)"
                if fastest.looks_fast_but_deadly
                else f"{fastest.eta_min} min · {fastest.distance_km} km"
            )
            st.markdown(
                render_kpi_card(
                    f"Standard Maps Fastest · {fastest.eta_min} min ({fastest.distance_km} km)",
                    f"Safety {fastest.vru_safety_score}/100",
                    fast_hint,
                    fast_color,
                ),
                unsafe_allow_html=True,
            )
        with col_safe:
            st.markdown(
                render_kpi_card(
                    f"VRU-Pulse Safe Route · {safest.eta_min} min ({safest.distance_km} km)",
                    f"Safety {safest.vru_safety_score}/100",
                    f"+{safety_gain:.1f} safety score for {eta_diff:+.1f} min · {safest.data_source}",
                    "#10B981",
                ),
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            render_kpi_card(
                f"{safest.label} · {safest.eta_min} min ({safest.distance_km} km)",
                f"Safety {safest.vru_safety_score}/100",
                f"Only one corridor available — Hands-Free 300m Blind-Spot Caution Active ({safest.data_source})",
                "#F59E0B" if safest.vru_safety_score < 65.0 else "#10B981",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    map_col, alert_col = st.columns([1.25, 1.0])
    with map_col:
        all_pts = [pt for r in routes for pt in r.coordinates_latlon]
        mid_lat = sum(p[0] for p in all_pts) / len(all_pts)
        mid_lon = sum(p[1] for p in all_pts) / len(all_pts)
        rmap = folium.Map(location=[mid_lat, mid_lon], zoom_start=13, tiles="OpenStreetMap")
        _apply_dark_leaflet_css(rmap)

        # Draw hazard corridor zones from video-audited junctions in SQLite
        for _, row in summary_df.iterrows():
            risk = float(row["vru_risk_index"])
            if risk >= 45.0:
                folium.Circle(
                    location=[float(row["latitude"]), float(row["longitude"])],
                    radius=float(preset.hazard_radius_m),
                    color="#EF4444",
                    weight=1.5,
                    dash_array="6 6",
                    fill=True,
                    fill_color="#EF4444",
                    fill_opacity=0.14,
                    tooltip=f"Video Hazard Zone: {row['name']} (Risk {risk:.0f}/100)",
                ).add_to(rmap)

        # Draw fastest/risky route first, then recommended safe route brightly on top
        for r in routes:
            if not r.is_recommended_safe:
                folium.PolyLine(
                    r.coordinates_latlon,
                    color="#EF4444" if r.vru_safety_score < 65.0 else "#F59E0B",
                    weight=5,
                    opacity=0.85,
                    dash_array="8 6",
                    tooltip=f"{r.label}: {r.eta_min} min · Safety {r.vru_safety_score}/100",
                ).add_to(rmap)
        folium.PolyLine(
            safest.coordinates_latlon,
            color="#F59E0B" if (len(routes) == 1 and safest.vru_safety_score < 65.0) else "#10B981",
            weight=6.5,
            opacity=0.95,
            tooltip=f"{safest.label}: {safest.eta_min} min · Safety {safest.vru_safety_score}/100",
        ).add_to(rmap)

        folium.CircleMarker(
            location=origin, radius=8, color="#38BDF8", fill=True, fill_color="#38BDF8", fill_opacity=1.0, tooltip="Trip Start"
        ).add_to(rmap)
        folium.CircleMarker(
            location=dest, radius=8, color="#FBBF24", fill=True, fill_color="#FBBF24", fill_opacity=1.0, tooltip="Destination"
        ).add_to(rmap)
        st_folium(rmap, height=420, use_container_width=True)

    with alert_col:
        st.markdown("**Active Rider & Pedestrian Shield Advisories**")
        if fastest.route_index != safest.route_index and fastest.looks_fast_but_deadly:
            st.markdown(
                '<div class="vru-info-panel" style="border-left:3px solid #EF4444;">'
                '<div style="font-size:0.76rem;font-weight:700;color:#F87171;text-transform:uppercase;">Why Google Maps Gets This Wrong</div>'
                f'<div style="color:#E2E8F0;font-size:0.88rem;margin-top:4px;">'
                f'{fastest.hazard_hits[0].warning_text if fastest.hazard_hits else "Crosses high-risk corridor."}'
                '</div></div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="vru-info-panel" style="border-left:3px solid #10B981;">'
            '<div style="font-size:0.76rem;font-weight:700;color:#34D399;text-transform:uppercase;margin-bottom:6px;">300m Spoken Co-Pilot Cautions (Recommended Path)</div>'
            + "".join(
                f'<div style="color:#E2E8F0;font-size:0.88rem;margin-bottom:6px;">• {msg}</div>'
                for msg in safest.copilot_alerts
            )
            + '</div>',
            unsafe_allow_html=True,
        )

        if fastest.hazard_hits:
            st.markdown("**Hazards Triggering Detour / Caution (From Video & OSM):**")
            hz_rows = [
                {
                    "Junction": h.name,
                    "Gap (m)": int(h.min_distance_m),
                    "Near-Miss": h.near_miss_count,
                }
                for h in fastest.hazard_hits
            ]
            st.dataframe(
                pd.DataFrame(hz_rows),
                width="stretch",
                hide_index=True,
                column_config={
                    "Junction": st.column_config.TextColumn("Junction", width="medium"),
                    "Gap (m)": st.column_config.NumberColumn("Gap (m)", width="small"),
                    "Near-Miss": st.column_config.NumberColumn("Near-Miss", width="small"),
                },
            )


def _render_fixes_and_map_tab(db: DatabaseManager, summary_df: pd.DataFrame) -> None:
    render_section_header(
        "3. Junction Priority Map, Before/After & Permanent Fixes",
        "STEP 3 · FIXES & ACCOUNTABILITY",
    )
    st.markdown(
        '<div class="vru-info-panel">'
        'While <b>Safe-Route Shield</b> protects riders tonight, these rankings combine video near-misses + dark-hour exposure + OpenStreetMap crossing audits to show authorities which crossings need permanent upgrades first.'
        '</div>',
        unsafe_allow_html=True,
    )

    if not summary_df.empty:
        total_events = int(summary_df["total_events"].sum())
        low_light_events = int(summary_df["low_light_events"].sum())
        low_light_pct = round((low_light_events / total_events) * 100.0, 1) if total_events else 0.0
        budget_df = db.fetch_df("SELECT COALESCE(SUM(estimated_cost_inr), 0) AS total_inr FROM interventions;")
        total_budget = int(budget_df["total_inr"].iloc[0]) if not budget_df.empty else 0

        col1, col2, col3, col4 = st.columns(4)
        col1.markdown(
            render_kpi_card("Junctions Tracked", f"{len(summary_df)}", "Crossings & market stretches", "#38BDF8"),
            unsafe_allow_html=True,
        )
        col2.markdown(
            render_kpi_card("Logged Safety Events", f"{total_events:,}", "Video + baseline risk events", "#F59E0B"),
            unsafe_allow_html=True,
        )
        col3.markdown(
            render_kpi_card("Dark / Rain Share", f"{low_light_pct}%", f"{low_light_events} low-visibility events", "#EF4444"),
            unsafe_allow_html=True,
        )
        col4.markdown(
            render_kpi_card("Total Fix Budget", f"₹{total_budget:,}", "Across all recommended fixes", "#10B981"),
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        ranked_df = summary_df.copy()
        ranked_df["why_flagged"] = ranked_df.apply(_why_flagged_summary, axis=1)

        left, right = st.columns([1.05, 1.05])
        with left:
            center_lat = float(ranked_df["latitude"].mean())
            center_lon = float(ranked_df["longitude"].mean())
            fmap = folium.Map(location=[center_lat, center_lon], zoom_start=5, tiles="OpenStreetMap")
            _apply_dark_leaflet_css(fmap)
            for _, row in ranked_df.iterrows():
                hex_col = _risk_hex(float(row["vru_risk_index"]))
                popup_html = (
                    "<div style='font-family:Segoe UI,sans-serif;min-width:230px;color:#0F172A;'>"
                    f"<div style='font-weight:700;font-size:14px;margin-bottom:4px;'>{row['name']}</div>"
                    f"<div style='font-size:12px;color:#475569;margin-bottom:6px;'>{row['city_or_district']}</div>"
                    f"<div><b>Priority Score:</b> <span style='color:{hex_col};font-weight:700;'>{row['vru_risk_index']}/100</span></div>"
                    f"<div style='margin-top:3px;'><b>Why Flagged:</b> {row['why_flagged']}</div>"
                    "</div>"
                )
                folium.CircleMarker(
                    location=[float(row["latitude"]), float(row["longitude"])],
                    radius=9 + min(13, float(row["vru_risk_index"]) / 9.0),
                    color=hex_col,
                    weight=2.5,
                    fill=True,
                    fill_color=hex_col,
                    fill_opacity=0.68,
                    popup=folium.Popup(popup_html, max_width=290),
                    tooltip=f"{row['name']} · {row['why_flagged']}",
                ).add_to(fmap)
            st_folium(fmap, height=400, use_container_width=True)

        with right:
            st.markdown("**Priority Ranking & Why Each Junction Was Flagged**")
            st.dataframe(
                ranked_df[["name", "vru_risk_index", "why_flagged"]],
                width="stretch",
                height=370,
                hide_index=True,
                column_config={
                    "name": st.column_config.TextColumn("Junction", width="medium"),
                    "vru_risk_index": st.column_config.ProgressColumn(
                        "Priority /100", min_value=0, max_value=100, format="%.1f", width="small"
                    ),
                    "why_flagged": st.column_config.TextColumn("Why Flagged", width="medium"),
                },
            )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    _render_interventions_tab(db)

    osm_df = db.fetch_df(
        "SELECT corridor_id, crossing_nodes, zebra_marked_nodes, traffic_signal_nodes, "
        "street_lamp_nodes, lit_road_ways, fetched_at FROM osm_infrastructure ORDER BY corridor_id;"
    )
    real_crash_df = db.fetch_df(
        "SELECT dataset_name, region_or_state, category, metric_name, metric_value, source_url "
        "FROM real_crash_records LIMIT 30;"
    )
    with st.expander("📍 Underlying Open Data (OpenStreetMap Infrastructure & Public Indian Crash CSVs)", expanded=False):
        c_osm, c_crash = st.columns(2)
        with c_osm:
            st.markdown("**OpenStreetMap Audit (600m radius)**")
            st.dataframe(osm_df, width="stretch", height=220, hide_index=True)
        with c_crash:
            st.markdown("**Ingested Public Indian Crash Records (CSV → SQLite)**")
            st.dataframe(real_crash_df, width="stretch", height=220, hide_index=True)


def _render_interventions_tab(db: DatabaseManager) -> None:

    st.markdown("**Before vs. After Pilot Impact (`Baseline` vs. `Post-Intervention`)**")
    pilot_df = db.get_pilot_comparison_df()
    if not pilot_df.empty:
        paired = []
        for cid, grp in pilot_df.groupby("corridor_id"):
            phases = set(grp["pilot_phase"].tolist())
            if "Baseline" in phases and "Post-Intervention" in phases:
                base_rows = grp[grp["pilot_phase"] == "Baseline"]
                post_rows = grp[grp["pilot_phase"] == "Post-Intervention"]
                base_rate = float(base_rows["events_per_100_frames"].fillna(0.0).mean())
                post_rate = float(post_rows["events_per_100_frames"].fillna(0.0).mean())
                base_ev = int(base_rows["total_events"].fillna(0).sum())
                post_ev = int(post_rows["total_events"].fillna(0).sum())
                rate_delta = round(((post_rate - base_rate) / base_rate) * 100.0, 1) if base_rate > 0 else 0.0
                paired.append((cid, base_ev, post_ev, base_rate, post_rate, rate_delta))
        if paired:
            dcols = st.columns(min(3, len(paired)))
            for idx, (cid, b_ev, p_ev, b_rate, p_rate, r_del) in enumerate(paired[:3]):
                dcols[idx].markdown(
                    render_kpi_card(
                        f"Measured Drop · {cid}",
                        f"{r_del:+.1f}% Risk Rate",
                        f"Before {b_ev} ev ({b_rate:.2f}/100f) → After {p_ev} ev ({p_rate:.2f}/100f)",
                        "#10B981" if r_del <= 0 else "#F59E0B",
                    ),
                    unsafe_allow_html=True,
                )
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        st.dataframe(pilot_df, width="stretch", hide_index=True)

    beh = db.get_behavioral_summary()
    top_label = beh["top_corridors"][0]["name"] if beh["top_corridors"] else "Monitored Junctions"
    st.markdown(
        '<div class="vru-info-panel" style="border-left:3px solid #F59E0B;margin-top:8px;">'
        '<div style="font-size:0.78rem;font-weight:700;color:#FBBF24;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:6px;">Theme 02 · 18–45 Rider &amp; Pedestrian Behavioral Action Brief</div>'
        f'<div style="color:#E2E8F0;font-size:0.9rem;line-height:1.55;">'
        f'<b>Top Priority Junction:</b> {top_label} · '
        f'<b>No-Helmet Flags:</b> <code>{beh["no_helmet_flags"]}</code> · '
        f'<b>Triple-Riding:</b> <code>{beh["triple_riding_flags"]}</code> · '
        f'<b>Dark/Rain Share:</b> <code>{beh["low_light_pct"]}%</code><br>'
        '<span style="color:#94A3B8;">Recommended Campus / Ward Nudges: (1) Peak 6–9 PM gate helmet pledges (₹15k), '
        '(2) Retro-reflective sticker kits for dusk corridors, (3) 1.5m close-pass awareness signage at raised crossings.</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="Download Engineering Audit Report (.md)",
            data=db.export_pilot_audit_markdown(),
            file_name="vru_pulse_pilot_audit_report.md",
            mime="text/markdown",
            width="stretch",
        )
    with dl2:
        st.download_button(
            label="Download 18–45 Behavioral & Campus Brief (.md)",
            data=db.export_behavioral_brief_markdown(),
            file_name="vru_pulse_behavioral_brief.md",
            mime="text/markdown",
            width="stretch",
        )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    st.markdown("**Low-Cost Physical & Enforcement Fixes Matched to Each Junction**")
    int_df = db.fetch_df(
        """
        SELECT i.intervention_id, c.name AS corridor_name, i.target_pillar,
               i.recommended_action, i.deployer_agency, i.estimated_cost_inr,
               i.expected_impact, i.status
        FROM interventions i
        JOIN corridors c ON i.corridor_id = c.corridor_id
        ORDER BY i.estimated_cost_inr ASC;
        """
    )
    st.dataframe(
        int_df,
        width="stretch",
        hide_index=True,
        column_config={
            "intervention_id": st.column_config.NumberColumn("#", width="small"),
            "corridor_name": st.column_config.TextColumn("Junction"),
            "target_pillar": st.column_config.TextColumn("Focus"),
            "recommended_action": st.column_config.TextColumn("Recommended Fix"),
            "deployer_agency": st.column_config.TextColumn("Agency"),
            "estimated_cost_inr": st.column_config.NumberColumn("Est. Cost", format="₹%d"),
            "expected_impact": st.column_config.TextColumn("Expected Impact"),
            "status": st.column_config.TextColumn("Status"),
        },
    )

    if not int_df.empty:
        with st.expander("Update Fix Status (Mark Approved or Piloted)"):
            id_to_update = st.selectbox("Intervention #", int_df["intervention_id"].tolist())
            new_status = st.selectbox("New Status", ["Proposed", "Approved", "Piloted"])
            if st.button("Save Status"):
                with db.connect() as conn:
                    conn.execute(
                        "UPDATE interventions SET status = ? WHERE intervention_id = ?;",
                        (new_status, int(id_to_update)),
                    )
                st.success(f"Updated fix #{id_to_update} -> {new_status}")
                st.rerun()

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    breakdown_df = db.get_lighting_breakdown_df()
    color_seq = ["#38BDF8", "#F59E0B", "#EF4444", "#10B981"]
    c1, c2 = st.columns(2)
    with c1:
        if not breakdown_df.empty:
            light_agg = breakdown_df.groupby(["lighting_condition", "vru_type"], as_index=False)["event_count"].sum()
            fig_light = px.bar(
                light_agg,
                x="lighting_condition",
                y="event_count",
                color="vru_type",
                barmode="group",
                title="VRU Conflicts by Lighting Condition",
                labels={"lighting_condition": "", "event_count": "Events", "vru_type": "VRU"},
                color_discrete_sequence=color_seq,
            )
            st.plotly_chart(style_plotly_dark(fig_light), width="stretch", config={"displayModeBar": False})
    with c2:
        if not breakdown_df.empty:
            type_agg = breakdown_df.groupby(["conflict_type", "lighting_condition"], as_index=False)["event_count"].sum()
            fig_type = px.bar(
                type_agg,
                y="conflict_type",
                x="event_count",
                color="lighting_condition",
                orientation="h",
                title="Conflict Types Across Lighting Regimes",
                labels={"conflict_type": "", "event_count": "Events", "lighting_condition": "Lighting"},
                color_discrete_map={
                    "Day": "#38BDF8",
                    "Dusk/Shadow": "#F59E0B",
                    "Night": "#818CF8",
                    "Rain/Blur": "#EF4444",
                },
            )
            st.plotly_chart(style_plotly_dark(fig_type), width="stretch", config={"displayModeBar": False})


def _is_safe_readonly_sql(sql: str) -> bool:
    """Allow a single read-only SELECT or WITH query without mutating keywords."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned or ";" in cleaned:
        return False
    if not re.match(r"^(select|with)\b", cleaned, flags=re.IGNORECASE):
        return False
    forbidden = r"\b(insert|update|delete|drop|alter|attach|detach|pragma|replace|create|vacuum)\b"
    return re.search(forbidden, cleaned, flags=re.IGNORECASE) is None


def _render_benchmarks_tab(db: DatabaseManager) -> None:
    render_section_header("4. AI Accuracy & Honest Limits (CoERS Rule 02)", "TRANSPARENT FAILURE BOUNDARIES")

    b1, b2, b3 = st.columns(3)
    b1.markdown(
        render_kpi_card("Daylight Helmet AI", "92.07%", "171 CC-BY-4.0 crops · 5.64 ms/crop", "#10B981"),
        unsafe_allow_html=True,
    )
    b2.markdown(
        render_kpi_card("Low-Light / Dusk AI", "93.67%", "91.1% precision · vs 0% heuristic", "#38BDF8"),
        unsafe_allow_html=True,
    )
    b3.markdown(
        render_kpi_card("Honesty Abstention", "Unknown (<0.65)", "Abstains safely in blinding glare/rain", "#F59E0B"),
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    st.markdown(
        '<div class="vru-info-panel">'
        'Instead of pretending 100% accuracy, <b>VRU-Pulse</b> documents exactly where computer vision degrades—oncoming headlight bloom (<code>&gt;240</code>), severe rain motion blur (<code>&lt;45</code> Laplacian), and steep camera angles—and abstains as <code>Unknown</code> instead of issuing false alerts.'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.button("Run Live Night-Glare & Rain Stress Test", type="primary"):
        frames = generate_visibility_stress_frames()
        cols = st.columns(len(frames))
        for idx, (label, frame) in enumerate(frames.items()):
            vis = analyze_frame_visibility(frame)
            cols[idx].image(frame[:, :, ::-1], caption=label, width="stretch")
            cols[idx].markdown(
                f'<div class="vru-info-panel" style="font-size:0.84rem;line-height:1.6;">'
                f'<b>Condition:</b> {vis.lighting_condition}<br>'
                f'<b>Luminance:</b> <code>{vis.mean_luminance}</code> · '
                f'<b>Glare:</b> <code>{vis.glare_ratio}</code><br>'
                f'<b>Blur Var:</b> <code>{vis.blur_laplacian_var}</code> · '
                f'<b>Risk:</b> <code>{vis.visibility_risk_score}</code> ({vis.visibility_rating})'
                f'</div>',
                unsafe_allow_html=True,
            )

    bench_df = db.fetch_df("SELECT * FROM benchmark_runs ORDER BY run_id DESC;")
    if not bench_df.empty:
        st.dataframe(bench_df, width="stretch", hide_index=True)

    with st.expander("🛠️ Developer & Judge SQL Verification Console (Read-Only)", expanded=False):
        presets = {
            "Corridor Risk Ranking": "SELECT corridor_id, name, vru_risk_index, near_miss_count, low_light_events FROM vw_corridor_risk_summary;",
            "Night & Rain VRU Events": "SELECT event_id, corridor_id, lighting_condition, vru_type, conflict_type, severity_score, clearance_m, rel_speed_kmh, source_mode FROM vru_events WHERE lighting_condition IN ('Night', 'Rain/Blur') ORDER BY severity_score DESC LIMIT 25;",
            "Real CV vs Demo Split": "SELECT source_mode, vru_type, COUNT(*) AS events, ROUND(AVG(severity_score), 3) AS avg_sev FROM vru_events GROUP BY source_mode, vru_type;",
            "Cheapest High-Impact Fixes": "SELECT c.name, i.target_pillar, i.deployer_agency, i.estimated_cost_inr, i.status FROM interventions i JOIN corridors c ON i.corridor_id = c.corridor_id ORDER BY i.estimated_cost_inr ASC;",
        }
        preset_choice = st.selectbox("Sample Query", list(presets.keys()))
        query_text = st.text_area("SQL Query (`SELECT` only)", value=presets[preset_choice], height=105)
        if st.button("Execute SQL Query"):
            if not _is_safe_readonly_sql(query_text):
                st.error("Only single read-only SELECT / WITH queries are permitted.")
            else:
                st.dataframe(db.fetch_df(query_text.strip()), width="stretch", hide_index=True)


def main() -> None:
    db = get_db()
    corridors_df = db.fetch_df("SELECT * FROM corridors ORDER BY corridor_id;")
    summary_df = db.get_corridor_summary_df()

    count_map = _render_sidebar(db, corridors_df)
    render_hero_header(
        cv_events=count_map.get("CV_VIDEO", 0),
        custom_model_active=CUSTOM_HELMET_MODEL_PATH.exists(),
        corridor_count=len(summary_df),
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1️⃣ Analyze Road Video",
            "2️⃣ Live Safe-Route Shield",
            "3️⃣ Fixes, Impact & Map",
            "4️⃣ AI Accuracy & Limits",
        ]
    )
    with tab1:
        _render_video_analyzer_tab(db, corridors_df)
    with tab2:
        _render_safe_route_tab(db, summary_df)
    with tab3:
        _render_fixes_and_map_tab(db, summary_df)
    with tab4:
        _render_benchmarks_tab(db)


if __name__ == "__main__":
    main()
