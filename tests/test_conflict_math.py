"""Unit tests for rider-motorcycle pairing, triple-riding, close-pass, and TTC math."""

from __future__ import annotations

from vru_pulse.conflict_math import (
    BoxDetection,
    SimpleTrackAssigner,
    box_edge_distance,
    estimate_ttc_proxy,
    evaluate_vru_conflicts,
    pair_riders_and_motorcycles,
)


def test_rider_pairing_separates_riders_and_pedestrians() -> None:
    moto = BoxDetection(1, "motorcycle", 0.9, (200, 260, 300, 380))
    rider1 = BoxDetection(2, "person", 0.9, (215, 200, 265, 340))
    rider2 = BoxDetection(3, "person", 0.85, (250, 210, 295, 345))
    ped = BoxDetection(4, "person", 0.88, (480, 250, 520, 380))

    groups, pedestrians = pair_riders_and_motorcycles([rider1, rider2, ped], [moto])
    assert len(groups) == 1
    assert len(groups[0].riders) == 2
    assert not groups[0].is_triple_riding
    assert len(pedestrians) == 1
    assert pedestrians[0].track_id == 4


def test_triple_riding_and_close_pass_detection() -> None:
    moto = BoxDetection(10, "motorcycle", 0.9, (200, 260, 300, 380))
    r1 = BoxDetection(11, "person", 0.9, (205, 195, 240, 330))
    r2 = BoxDetection(12, "person", 0.9, (235, 195, 270, 330))
    r3 = BoxDetection(13, "person", 0.9, (260, 195, 298, 330))
    truck = BoxDetection(14, "truck", 0.92, (315, 220, 460, 390))

    groups, pedestrians = pair_riders_and_motorcycles([r1, r2, r3], [moto])
    assert groups[0].is_triple_riding

    obs, gaps = evaluate_vru_conflicts(
        rider_groups=groups,
        pedestrians=pedestrians,
        four_wheelers=[truck],
        frame_shape=(480, 640),
        visibility_risk_score=0.5,
    )
    conflict_types = {o.conflict_type for o in obs}
    assert "Triple-Riding" in conflict_types
    assert "Close-Pass" in conflict_types
    assert ("2W", 10, 14) in gaps


def test_pedestrian_crossing_conflict_and_ttc() -> None:
    ped = BoxDetection(20, "person", 0.88, (300, 280, 330, 380))
    car = BoxDetection(21, "car", 0.91, (350, 290, 460, 385))

    assert box_edge_distance(ped.xyxy, car.xyxy) == 20.0
    ttc = estimate_ttc_proxy(current_gap_norm=0.025, prev_gap_norm=0.055, dt_sec=0.2)
    assert ttc is not None and ttc < 0.3

    obs, _ = evaluate_vru_conflicts(
        rider_groups=[],
        pedestrians=[ped],
        four_wheelers=[car],
        frame_shape=(480, 640),
        visibility_risk_score=0.75,
        prev_pair_gaps={("PED", 20, 21): 0.055},
        dt_sec=0.2,
    )
    assert any(o.conflict_type == "Crossing-Conflict" and o.vru_type == "Pedestrian" for o in obs)


def test_simple_track_assigner_preserves_ids() -> None:
    tracker = SimpleTrackAssigner(max_dist_px=80.0)
    f1 = tracker.update([BoxDetection(None, "person", 0.4, (100, 100, 140, 200))])
    f2 = tracker.update([BoxDetection(None, "person", 0.45, (112, 102, 152, 202))])
    assert f1[0].track_id == f2[0].track_id


def test_depth_plane_guard_rejects_foreground_background_mismatch() -> None:
    # Foreground pedestrian on footbridge (y2=455) vs distant lane car (y2=395)
    fg_ped = BoxDetection(30, "person", 0.65, (400, 360, 430, 455))
    bg_car = BoxDetection(31, "car", 0.65, (440, 365, 500, 395))
    obs, _ = evaluate_vru_conflicts(
        rider_groups=[],
        pedestrians=[fg_ped],
        four_wheelers=[bg_car],
        frame_shape=(540, 960),
        visibility_risk_score=0.2,
    )
    assert not any(o.conflict_type == "Crossing-Conflict" for o in obs)


def test_bicycle_does_not_trigger_motorcycle_helmet_violation() -> None:
    bike = BoxDetection(40, "bicycle", 0.85, (200, 250, 280, 340))
    rider = BoxDetection(41, "person", 0.85, (215, 200, 265, 310))
    groups, pedestrians = pair_riders_and_motorcycles([rider], [bike])
    obs, _ = evaluate_vru_conflicts(
        rider_groups=groups,
        pedestrians=pedestrians,
        four_wheelers=[],
        frame_shape=(480, 640),
        visibility_risk_score=0.1,
        helmet_predictions={41: "No-Helmet"},
    )
    assert not any(o.conflict_type == "No-Helmet-Preview" for o in obs)
