"""Clearly-labeled synthetic traffic conflict simulator & Rule-02 stress-test frames."""

from __future__ import annotations

import random
from typing import Any

import cv2
import numpy as np

from .database import DatabaseManager
from .visibility import analyze_frame_visibility


def run_synthetic_scenario(
    db: DatabaseManager,
    corridor_id: str,
    scenario_name: str = "Night Unlit Market Crossing",
    event_count: int = 12,
    seed: int = 42,
) -> int:
    """Populate deterministic SYNTHETIC_DEMO events to preview SQL analytics & maps.

    All rows are explicitly tagged source_mode='SYNTHETIC_DEMO' so judges can
    separate simulation runs from real CV_VIDEO telemetry.
    """
    rng = random.Random(seed + hash(corridor_id) % 1000)

    scenario_profiles = {
        "Day Campus Rush": {
            "lighting": "Day",
            "lum_range": (135.0, 195.0),
            "glare_range": (0.001, 0.008),
            "rating": "Adequate Visibility",
            "vru_weights": [("Two-Wheeler", 0.72), ("Pedestrian", 0.28)],
            "conflicts": ["Close-Pass", "No-Helmet-Preview", "Triple-Riding", "Crossing-Conflict"],
        },
        "Night Unlit Market Crossing": {
            "lighting": "Night",
            "lum_range": (24.0, 56.0),
            "glare_range": (0.020, 0.055),
            "rating": "High Invisibility Risk",
            "vru_weights": [("Pedestrian", 0.55), ("Two-Wheeler", 0.45)],
            "conflicts": ["Crossing-Conflict", "Low-Visibility-Exposure", "Close-Pass", "No-Helmet-Preview"],
        },
        "Rainy Highway Shoulder": {
            "lighting": "Rain/Blur",
            "lum_range": (55.0, 92.0),
            "glare_range": (0.015, 0.042),
            "rating": "High Invisibility Risk",
            "vru_weights": [("Two-Wheeler", 0.65), ("Pedestrian", 0.35)],
            "conflicts": ["Close-Pass", "Low-Visibility-Exposure", "Crossing-Conflict"],
        },
    }
    profile = scenario_profiles.get(scenario_name, scenario_profiles["Night Unlit Market Crossing"])
    avg_lum = round(sum(profile["lum_range"]) / 2.0, 2)
    avg_glare = round(sum(profile["glare_range"]) / 2.0, 4)

    session_id = db.insert_session(
        corridor_id=corridor_id,
        source_name=f"[SIMULATION] {scenario_name}",
        source_mode="SYNTHETIC_DEMO",
        lighting_condition=profile["lighting"],
        frames_analyzed=180,
        fps=15.0,
        avg_luminance=avg_lum,
        avg_glare_ratio=avg_glare,
        visibility_rating=profile["rating"],
    )

    events: list[dict[str, Any]] = []
    for idx in range(event_count):
        vru_type = rng.choices(
            [v[0] for v in profile["vru_weights"]],
            weights=[v[1] for v in profile["vru_weights"]],
            k=1,
        )[0]
        if vru_type == "Pedestrian":
            conflict_type = rng.choice(["Crossing-Conflict", "Low-Visibility-Exposure"])
            helmet_status = "Not-Applicable"
        else:
            conflict_type = rng.choice(
                [c for c in profile["conflicts"] if c != "Crossing-Conflict"]
            )
            if conflict_type == "No-Helmet-Preview":
                helmet_status = "No-Helmet"
            elif profile["lighting"] in {"Night", "Rain/Blur"}:
                helmet_status = rng.choice(["Unknown", "No-Helmet", "Helmet"])
            else:
                helmet_status = rng.choice(["Helmet", "No-Helmet"])

        lum = round(rng.uniform(*profile["lum_range"]), 2)
        glare = round(rng.uniform(*profile["glare_range"]), 4)
        min_gap = round(rng.uniform(0.015, 0.082), 4) if conflict_type in {"Close-Pass", "Crossing-Conflict"} else None
        clearance_m = round(min_gap * 16.5, 2) if min_gap is not None else None
        rel_speed_kmh = round(rng.uniform(18.0, 46.0), 1) if min_gap is not None else None
        ttc = round(rng.uniform(0.5, 2.2), 2) if min_gap is not None else None
        base_sev = 0.72 if profile["lighting"] in {"Night", "Rain/Blur"} else 0.54
        severity = round(min(0.98, max(0.32, base_sev + rng.uniform(-0.14, 0.22))), 3)

        events.append(
            {
                "session_id": session_id,
                "corridor_id": corridor_id,
                "frame_idx": idx * 14,
                "timestamp_sec": round(idx * 0.95, 2),
                "lighting_condition": profile["lighting"],
                "vru_type": vru_type,
                "conflict_type": conflict_type,
                "severity_score": severity,
                "min_gap_norm": min_gap,
                "clearance_m": clearance_m,
                "rel_speed_kmh": rel_speed_kmh,
                "ttc_proxy_sec": ttc,
                "luminance_score": lum,
                "glare_ratio": glare,
                "helmet_status": helmet_status,
                "detector_confidence": round(rng.uniform(0.58, 0.89), 3),
                "source_mode": "SYNTHETIC_DEMO",
                "notes": f"Synthetic simulation scenario: {scenario_name}",
            }
        )

    inserted = db.insert_events(events)
    db.refresh_interventions_for_corridor(corridor_id)
    return inserted


def generate_visibility_stress_frames() -> dict[str, np.ndarray]:
    """Generate controlled synthetic road frames for automated visibility unit/stress tests."""
    h, w = 480, 640

    # 1. Clear daylight frame with crisp lane markings and contrast
    day = np.full((h, w, 3), (155, 160, 165), dtype=np.uint8)
    cv2.rectangle(day, (0, 0), (w, 160), (210, 195, 175), -1)
    for x in range(40, w, 90):
        cv2.rectangle(day, (x, 300), (x + 45, 390), (245, 245, 245), -1)

    # 2. Dark unlit night frame with oncoming bright headlight bloom
    night_glare = np.full((h, w, 3), (18, 20, 26), dtype=np.uint8)
    cv2.circle(night_glare, (210, 230), 26, (255, 255, 255), -1)
    cv2.circle(night_glare, (280, 230), 26, (255, 255, 255), -1)
    cv2.circle(night_glare, (210, 230), 48, (185, 185, 185), 4)

    # 3. Rainy motion-blurred dusk frame
    rain_base = np.full((h, w, 3), (72, 74, 78), dtype=np.uint8)
    cv2.rectangle(rain_base, (120, 250), (500, 340), (95, 95, 98), -1)
    rain_blur = cv2.GaussianBlur(rain_base, (25, 25), 8.0)

    # Verify helper executes cleanly on generated frames
    _ = analyze_frame_visibility(day)
    return {
        "Daylight Clear": day,
        "Night Headlight Glare": night_glare,
        "Rain / Motion Blur": rain_blur,
    }
