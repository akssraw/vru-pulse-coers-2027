"""VRU-Pulse: Multi-view Streamlit Dashboard for CoERS Road Safety Hackathon 2027 (Theme 02)."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from vru_pulse.calibration import HomographyCalibrator
from vru_pulse.config import CUSTOM_HELMET_MODEL_PATH, DB_PATH, MODELS_DIR, VIDEOS_DIR

_yolo_cfg = MODELS_DIR / ".ultralytics"
_yolo_cfg.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_yolo_cfg))

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from vru_pulse.cv_analyzer import analyze_video_file
from vru_pulse.database import DatabaseManager
from vru_pulse.seed_data import seed_initial_database
from vru_pulse.simulator import generate_visibility_stress_frames, run_synthetic_scenario
from vru_pulse.visibility import analyze_frame_visibility

st.set_page_config(
    page_title="VRU-Pulse | CoERS Theme 02 Dashboard",
    page_icon="🛵",
    layout="wide",
)


@st.cache_resource
def get_db() -> DatabaseManager:
    """Initialize DB manager once and ensure starter schema/seed data exist."""
    db = DatabaseManager(DB_PATH)
    if not DB_PATH.exists():
        seed_initial_database(db, reset=True)
    else:
        db.init_db(reset=False)
    return db


def _risk_color(score: float) -> str:
    if score >= 70.0:
        return "red"
    if score >= 45.0:
        return "orange"
    return "green"


def _render_sidebar(db: DatabaseManager, corridors_df: pd.DataFrame) -> None:
    st.sidebar.title("VRU-Pulse Controls")
    st.sidebar.caption("Theme 02: Two-Wheeler Riders & Pedestrians")

    mode_counts = db.fetch_all(
        "SELECT source_mode, COUNT(*) AS cnt FROM vru_events GROUP BY source_mode;"
    )
    count_map = {r["source_mode"]: r["cnt"] for r in mode_counts}
    st.sidebar.info(
        f"**Data Transparency**\n\n"
        f"- Real CV Video Events: `{count_map.get('CV_VIDEO', 0)}`\n"
        f"- Synthetic Demo Events: `{count_map.get('SYNTHETIC_DEMO', 0)}`"
    )

    st.sidebar.subheader("Run Simulation Scenario")
    if not corridors_df.empty:
        corr_options = {
            f"{row['corridor_id']} - {row['name']}": row["corridor_id"]
            for _, row in corridors_df.iterrows()
        }
        selected_label = st.sidebar.selectbox("Target Corridor", list(corr_options.keys()))
        scenario = st.sidebar.selectbox(
            "Scenario Profile",
            ["Night Unlit Market Crossing", "Day Campus Rush", "Rainy Highway Shoulder"],
        )
        if st.sidebar.button("Add Simulation Run", width="stretch"):
            added = run_synthetic_scenario(db, corr_options[selected_label], scenario_name=scenario)
            st.sidebar.success(f"Logged {added} SYNTHETIC_DEMO events.")
            st.rerun()

    st.sidebar.divider()
    if st.sidebar.button("Reset DB to Starter Seed", width="stretch"):
        seed_initial_database(db, reset=True)
        st.sidebar.success("Database reset to starter seed.")
        st.rerun()


def _render_hotspot_map_tab(db: DatabaseManager, summary_df: pd.DataFrame) -> None:
    st.subheader("1. Corridor VRU Risk & Hotspot Map")
    if summary_df.empty:
        st.warning("No corridors found in SQLite. Click 'Reset DB to Starter Seed' in the sidebar.")
        return

    total_events = int(summary_df["total_events"].sum())
    low_light_events = int(summary_df["low_light_events"].sum())
    low_light_pct = round((low_light_events / total_events) * 100.0, 1) if total_events else 0.0
    budget_df = db.fetch_df("SELECT COALESCE(SUM(estimated_cost_inr), 0) AS total_inr FROM interventions;")
    total_budget = int(budget_df["total_inr"].iloc[0]) if not budget_df.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Monitored Corridors", len(summary_df))
    col2.metric("Logged VRU Events", total_events)
    col3.metric("Low-Light / Night Share", f"{low_light_pct}%")
    col4.metric("Est. Pilot Budget", f"₹{total_budget:,}")

    left, right = st.columns([1.3, 1.0])
    with left:
        center_lat = float(summary_df["latitude"].mean())
        center_lon = float(summary_df["longitude"].mean())
        fmap = folium.Map(location=[center_lat, center_lon], zoom_start=5, tiles="OpenStreetMap")

        for _, row in summary_df.iterrows():
            color = _risk_color(float(row["vru_risk_index"]))
            popup_html = (
                f"<b>{row['name']}</b><br>"
                f"City: {row['city_or_district']}<br>"
                f"VRU Risk Index: <b>{row['vru_risk_index']}/100</b><br>"
                f"2W Events: {row['two_wheeler_events']} | Pedestrian: {row['pedestrian_events']}<br>"
                f"Near-Misses: {row['near_miss_count']} | Low-Light: {row['low_light_events']}<br>"
                f"Streetlights: {'Yes' if row['has_streetlights'] else 'No'} | "
                f"Zebra Crossing: {'Yes' if row['has_zebra_crossing'] else 'No'}"
            )
            folium.CircleMarker(
                location=[float(row["latitude"]), float(row["longitude"])],
                radius=8 + min(12, float(row["vru_risk_index"]) / 10.0),
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.75,
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"{row['name']} (Risk {row['vru_risk_index']})",
            ).add_to(fmap)
        st_folium(fmap, height=430, use_container_width=True)

    with right:
        st.markdown("**SQL Composite Ranking (`vw_corridor_risk_summary`)**")
        display_cols = [
            "corridor_id",
            "name",
            "vru_risk_index",
            "near_miss_count",
            "low_light_events",
            "hist_vru_fatalities",
        ]
        st.dataframe(summary_df[display_cols], width="stretch", height=400)

    osm_df = db.fetch_df("SELECT corridor_id, crossing_nodes, zebra_marked_nodes, traffic_signal_nodes, street_lamp_nodes, lit_road_ways, fetched_at FROM osm_infrastructure ORDER BY corridor_id;")
    real_crash_df = db.fetch_df("SELECT dataset_name, region_or_state, category, metric_name, metric_value, source_url FROM real_crash_records LIMIT 30;")
    if not osm_df.empty or not real_crash_df.empty:
        c_osm, c_crash = st.columns(2)
        with c_osm:
            st.markdown("**Real OpenStreetMap Infrastructure Audit (600m radius)**")
            st.dataframe(osm_df, width="stretch", height=220)
        with c_crash:
            st.markdown("**Ingested Public Indian Crash Records (CSV -> SQLite)**")
            st.dataframe(real_crash_df, width="stretch", height=220)


def _render_video_analyzer_tab(db: DatabaseManager, corridors_df: pd.DataFrame) -> None:
    st.subheader("2. Video Conflict & Night-Visibility Analyzer (YOLOv8 + OpenCV)")
    helmet_mode = (
        "Custom YOLO Helmet Weights Detected (`models/helmet_yolov8.pt`)"
        if CUSTOM_HELMET_MODEL_PATH.exists()
        else "COCO `yolov8n.pt` + Rule-02 Headgear Heuristic Preview (drop custom weights in `models/helmet_yolov8.pt` to upgrade)"
    )
    st.caption(f"Active Detector Mode: {helmet_mode}")

    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    local_videos = sorted(
        [p for p in VIDEOS_DIR.glob("*") if p.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv", ".webm"}]
    )

    corr_map = {
        f"{r['corridor_id']} - {r['name']}": r["corridor_id"]
        for _, r in corridors_df.iterrows()
    }
    col_a, col_b, col_c = st.columns([1.4, 1.0, 1.0])
    chosen_corr_label = col_a.selectbox("Assign Video to Corridor", list(corr_map.keys()))
    frame_stride = col_b.slider("Process Every Nth Frame", min_value=1, max_value=10, value=3)
    max_frames = col_c.slider("Max Processed Frames", min_value=20, max_value=400, value=120, step=20)

    col_p1, col_p2 = st.columns(2)
    pilot_phase = col_p1.selectbox(
        "Pilot Phase Tag (for Before-vs-After Impact Evaluation)",
        ["Baseline", "Post-Intervention", "Monitoring"],
    )
    cal_choice = col_p2.selectbox(
        "Camera-Plane Meter Calibration",
        ["Auto-Scale (3.5m IRC Lane)", "4-Point Road Homography"],
    )
    homography_obj: HomographyCalibrator | None = None
    if cal_choice == "4-Point Road Homography":
        with st.expander("4-Point Lane Homography Coordinates (px -> meters)", expanded=True):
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

    roi_y_min_pct, roi_y_max_pct = st.slider(
        "Carriageway Vertical ROI (% of frame height, filters footbridges/sky)",
        min_value=0,
        max_value=100,
        value=(8, 98),
    )

    uploaded = st.file_uploader("Upload Road / Dashcam / CCTV Video (.mp4, .webm, .avi, .mov)", type=["mp4", "webm", "avi", "mov"])
    selected_local = st.selectbox(
        "Or pick a video placed inside data/videos/",
        ["(None)"] + [p.name for p in local_videos],
    )

    if st.button("Run YOLOv8 + OpenCV Analysis", type="primary"):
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
            st.warning("Please upload a video clip or add one to `data/videos/` first.")
        else:
            with st.spinner("Running YOLOv8 tracking, close-pass proximity, and luminance analysis..."):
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
                        f"Session #{result.session_id} complete: analyzed {result.frames_analyzed} frames "
                        f"({result.avg_latency_ms} ms/frame), logged {result.events_logged} CV_VIDEO events. "
                        f"Lighting: {result.dominant_lighting} ({result.visibility_rating})."
                    )
                    if result.keyframe_paths:
                        st.markdown("**Highest-Severity Annotated Keyframes:**")
                        img_cols = st.columns(min(2, len(result.keyframe_paths)))
                        for idx, kf in enumerate(result.keyframe_paths):
                            img_cols[idx % 2].image(str(kf), caption=kf.name, width="stretch")
                    st.rerun()
                finally:
                    if cleanup_temp and target_path.exists():
                        target_path.unlink(missing_ok=True)

    st.markdown("**Recent Analysis Sessions (SQL `analysis_sessions`)**")
    sessions_df = db.fetch_df(
        """
        SELECT session_id, corridor_id, source_name, source_mode, pilot_phase,
               calibration_mode, lighting_condition, frames_analyzed,
               avg_luminance, visibility_rating, created_at
        FROM analysis_sessions
        ORDER BY session_id DESC
        LIMIT 15;
        """
    )
    st.dataframe(sessions_df, width="stretch")


def _render_interventions_tab(db: DatabaseManager) -> None:
    st.subheader("3. Lighting, Behavior & Low-Cost Intervention Planner")
    breakdown_df = db.get_lighting_breakdown_df()

    c1, c2 = st.columns(2)
    with c1:
        if not breakdown_df.empty:
            fig_light = px.bar(
                breakdown_df,
                x="lighting_condition",
                y="event_count",
                color="vru_type",
                barmode="group",
                title="VRU Conflicts by Lighting Condition",
            )
            st.plotly_chart(fig_light, width="stretch")
    with c2:
        if not breakdown_df.empty:
            fig_type = px.bar(
                breakdown_df,
                x="conflict_type",
                y="event_count",
                color="lighting_condition",
                title="Conflict Types Across Lighting Regimes",
            )
            st.plotly_chart(fig_type, width="stretch")

    st.markdown("**Before vs. After Pilot Impact Evaluation (`vw_pilot_impact_comparison`)**")
    pilot_df = db.get_pilot_comparison_df()
    if not pilot_df.empty:
        st.dataframe(pilot_df, width="stretch")

    report_md = db.export_pilot_audit_markdown()
    st.download_button(
        label="Download Pilot Road Safety Audit Report (.md)",
        data=report_md,
        file_name="vru_pulse_pilot_audit_report.md",
        mime="text/markdown",
    )

    st.markdown("**SQL-Generated Engineering, Visibility & Behavior Interventions**")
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
    st.dataframe(int_df, width="stretch")

    if not int_df.empty:
        with st.expander("Update Intervention Pilot Status"):
            id_to_update = st.selectbox("Intervention ID", int_df["intervention_id"].tolist())
            new_status = st.selectbox("New Status", ["Proposed", "Approved", "Piloted"])
            if st.button("Save Status to SQLite"):
                with db.connect() as conn:
                    conn.execute(
                        "UPDATE interventions SET status = ? WHERE intervention_id = ?;",
                        (new_status, int(id_to_update)),
                    )
                st.success(f"Updated intervention #{id_to_update} -> {new_status}")
                st.rerun()


def _render_benchmarks_tab(db: DatabaseManager) -> None:
    st.subheader("4. Honest Stress-Testing & Failure Audit (CoERS Rule 02)")
    st.write(
        "CoERS Rule 02 requires reporting exact conditions and failure modes—especially at night, "
        "in rain, and on Indian rural/peri-urban roads. Run the live visibility stress test below "
        "to inspect frame luminance, glare ratios, and documented CV limitations."
    )

    if st.button("Run Live Visibility Stress-Test Frames"):
        frames = generate_visibility_stress_frames()
        cols = st.columns(len(frames))
        for idx, (label, frame) in enumerate(frames.items()):
            vis = analyze_frame_visibility(frame)
            cols[idx].image(frame[:, :, ::-1], caption=label, width="stretch")
            cols[idx].markdown(
                f"- Condition: **{vis.lighting_condition}**\n"
                f"- Mean Luminance: `{vis.mean_luminance}`\n"
                f"- Glare Ratio: `{vis.glare_ratio}`\n"
                f"- Blur Var: `{vis.blur_laplacian_var}`\n"
                f"- Risk Score: `{vis.visibility_risk_score}` ({vis.visibility_rating})"
            )

    bench_df = db.fetch_df("SELECT * FROM benchmark_runs ORDER BY run_id DESC;")
    if bench_df.empty:
        st.info("No benchmark runs saved yet. Run `uv run python scripts/run_benchmarks.py` to record baseline stress tests.")
    else:
        st.dataframe(bench_df, width="stretch")


def _is_safe_readonly_sql(sql: str) -> bool:
    """Allow a single read-only SELECT or WITH query without mutating keywords."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned or ";" in cleaned:
        return False
    if not re.match(r"^(select|with)\b", cleaned, flags=re.IGNORECASE):
        return False
    forbidden = r"\b(insert|update|delete|drop|alter|attach|detach|pragma|replace|create|vacuum)\b"
    return re.search(forbidden, cleaned, flags=re.IGNORECASE) is None


def _render_sql_console_tab(db: DatabaseManager) -> None:
    st.subheader("5. Live SQL Explorer (Read-Only `SELECT` Console)")
    presets = {
        "Corridor Risk Ranking": "SELECT corridor_id, name, vru_risk_index, near_miss_count, low_light_events FROM vw_corridor_risk_summary;",
        "Night & Rain VRU Events": "SELECT event_id, corridor_id, lighting_condition, vru_type, conflict_type, severity_score, luminance_score, source_mode FROM vru_events WHERE lighting_condition IN ('Night', 'Rain/Blur') ORDER BY severity_score DESC LIMIT 25;",
        "Real CV vs Synthetic Split": "SELECT source_mode, vru_type, COUNT(*) AS events, ROUND(AVG(severity_score), 3) AS avg_sev FROM vru_events GROUP BY source_mode, vru_type;",
        "Cheapest High-Impact Interventions": "SELECT c.name, i.target_pillar, i.deployer_agency, i.estimated_cost_inr, i.status FROM interventions i JOIN corridors c ON i.corridor_id = c.corridor_id ORDER BY i.estimated_cost_inr ASC;",
    }
    preset_choice = st.selectbox("Load Sample Query", list(presets.keys()))
    query_text = st.text_area("SQL Query (`SELECT` only)", value=presets[preset_choice], height=110)

    if st.button("Execute SQL Query"):
        if not _is_safe_readonly_sql(query_text):
            st.error("Only single read-only SELECT / WITH queries are permitted in the SQL Console.")
        else:
            st.dataframe(db.fetch_df(query_text.strip()), width="stretch")


def main() -> None:
    db = get_db()
    corridors_df = db.fetch_df("SELECT * FROM corridors ORDER BY corridor_id;")
    summary_df = db.get_corridor_summary_df()

    st.title("VRU-Pulse: Two-Wheeler & Pedestrian Safety Intelligence")
    st.caption(
        "CoERS IIT Madras Road Safety Hackathon 2027 · Theme 02 (Software-Only: Python + SQL + YOLOv8 + OpenCV)"
    )

    _render_sidebar(db, corridors_df)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Hotspot Map & Ranking",
            "Video Conflict Analyzer",
            "Interventions & Charts",
            "Rule-02 Failure Audit",
            "SQL Console",
        ]
    )
    with tab1:
        _render_hotspot_map_tab(db, summary_df)
    with tab2:
        _render_video_analyzer_tab(db, corridors_df)
    with tab3:
        _render_interventions_tab(db)
    with tab4:
        _render_benchmarks_tab(db)
    with tab5:
        _render_sql_console_tab(db)


if __name__ == "__main__":
    main()
