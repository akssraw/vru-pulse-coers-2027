"""Unit tests for pixel-to-meter calibration, homography, and pilot SQL comparison."""

from __future__ import annotations

from vru_pulse.calibration import (
    HomographyCalibrator,
    compute_clearance_and_speed,
    estimate_meters_per_pixel,
)
from vru_pulse.conflict_math import BoxDetection
from vru_pulse.database import DatabaseManager
from vru_pulse.seed_data import seed_initial_database


def test_homography_calibrator_maps_lane_width_to_meters() -> None:
    cal = HomographyCalibrator.from_correspondences(
        [(100, 200), (300, 200), (400, 400), (0, 400)],
        lane_width_m=3.5,
        stretch_length_m=10.0,
    )
    # Top-left and top-right road points should map ~3.5m apart
    box_a = (80, 140, 120, 200)
    box_b = (280, 140, 320, 200)
    dist_m = cal.ground_distance_m(box_a, box_b)
    assert 3.3 <= dist_m <= 3.7


def test_auto_scale_and_speed_computation() -> None:
    car = BoxDetection(1, "car", 0.9, (200, 200, 340, 310))  # width=140px -> ~1.75/140 = 0.0125 m/px
    scale = estimate_meters_per_pixel([car], frame_w=640)
    assert abs(scale - 0.0125) < 0.001

    vru = (140.0, 220.0, 170.0, 310.0)
    clr_m, spd_kmh = compute_clearance_and_speed(
        vru_box=vru,
        other_box=car.xyxy,
        edge_dist_px=30.0,
        prev_gap_m=2.0,
        dt_sec=0.2,
        meters_per_px=scale,
    )
    assert clr_m == 0.38
    assert spd_kmh is not None and spd_kmh > 20.0


def test_pilot_comparison_view_and_markdown_export(tmp_path) -> None:
    db = DatabaseManager(tmp_path / "pilot.db")
    seed_initial_database(db, reset=True)
    pilot_df = db.get_pilot_comparison_df()
    assert not pilot_df.empty
    assert "events_per_100_frames" in pilot_df.columns
    report = db.export_pilot_audit_markdown()
    assert "VRU-Pulse Pilot Road Safety Audit Report" in report
    assert "vw_pilot_impact_comparison" in report
