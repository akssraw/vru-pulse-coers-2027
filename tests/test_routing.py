"""Unit tests for Vision-Backed VRU Safe-Route & Blind-Spot Shield."""

from __future__ import annotations

import pandas as pd

from vru_pulse.routing import (
    CORRIDOR_TRIP_PRESETS,
    evaluate_trip_safety,
    haversine_m,
    min_distance_to_route_m,
    score_route_against_corridors,
)


def _sample_corridors_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "corridor_id": "CORR_OD_NH16",
                "name": "NH-16 Rasulgarh - Palasuni Crossing",
                "latitude": 20.2917,
                "longitude": 85.8622,
                "vru_risk_index": 100.0,
                "has_streetlights": 0,
                "has_zebra_crossing": 0,
                "low_light_events": 45,
                "near_miss_count": 71,
                "no_helmet_count": 47,
            }
        ]
    )


def test_haversine_and_route_proximity_math() -> None:
    d_zero = haversine_m(20.2917, 85.8622, 20.2917, 85.8622)
    assert d_zero == 0.0
    # Segment passes close to NH-16 Rasulgarh
    d_near = min_distance_to_route_m([(20.2900, 85.8615), (20.2934, 85.8629)], 20.2917, 85.8622)
    assert d_near < 15.0


def test_night_window_penalizes_unlit_corridor_more_than_daytime() -> None:
    df = _sample_corridors_df()
    risky_coords = [(20.2900, 85.8615), (20.2930, 85.8625)]

    day_score, hits_day, _ = score_route_against_corridors(
        risky_coords, df, time_window="Daytime Clear", user_type="Two-Wheeler Rider"
    )
    night_score, hits_night, alerts_night = score_route_against_corridors(
        risky_coords, df, time_window="Evening / Night (6 PM – 11 PM)", user_type="Two-Wheeler Rider"
    )

    assert len(hits_day) == 1 and len(hits_night) == 1
    assert night_score < day_score
    assert any("300m before NH-16 Rasulgarh" in a for a in alerts_night)


def test_evaluate_trip_safety_picks_safe_detour_over_deadly_fastest(tmp_path) -> None:
    df = _sample_corridors_df()
    cache_file = tmp_path / "routes_cache.json"
    cache_file.write_text(
        """
{
  "demo_trip_driving": [
    {
      "distance_km": 5.5,
      "eta_min": 8.0,
      "coordinates_latlon": [[20.2895, 85.8445], [20.2917, 85.8622], [20.3030, 85.8810]]
    },
    {
      "distance_km": 6.4,
      "eta_min": 10.5,
      "coordinates_latlon": [[20.2895, 85.8445], [20.3090, 85.8510], [20.3030, 85.8810]]
    }
  ]
}
        """.strip(),
        encoding="utf-8",
    )

    evals = evaluate_trip_safety(
        origin=CORRIDOR_TRIP_PRESETS["bhubaneswar_nh16"].origin,
        destination=CORRIDOR_TRIP_PRESETS["bhubaneswar_nh16"].destination,
        corridors_df=df,
        time_window="Evening / Night (6 PM – 11 PM)",
        cache_key="demo_trip",
        cache_path=cache_file,
        allow_network=False,
    )

    assert len(evals) == 2
    fastest = next(r for r in evals if r.is_fastest)
    safest = next(r for r in evals if r.is_recommended_safe)
    assert fastest.route_index == 0
    assert fastest.looks_fast_but_deadly is True
    assert safest.route_index == 1
    assert safest.vru_safety_score > fastest.vru_safety_score
