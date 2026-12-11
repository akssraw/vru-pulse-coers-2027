"""Unit tests for frame luminance, headlight glare, and rain/blur visibility scoring."""

from __future__ import annotations

from vru_pulse.simulator import generate_visibility_stress_frames
from vru_pulse.visibility import analyze_frame_visibility


def test_visibility_distinguishes_day_night_glare_and_blur() -> None:
    frames = generate_visibility_stress_frames()

    day = analyze_frame_visibility(frames["Daylight Clear"])
    night = analyze_frame_visibility(frames["Night Headlight Glare"])
    rain = analyze_frame_visibility(frames["Rain / Motion Blur"])

    assert day.lighting_condition == "Day"
    assert day.visibility_risk_score < 0.35

    assert night.lighting_condition in {"Night", "Rain/Blur"}
    assert night.glare_ratio > 0.005
    assert night.visibility_risk_score >= 0.65

    assert rain.lighting_condition == "Rain/Blur"
    assert rain.visibility_risk_score > day.visibility_risk_score
