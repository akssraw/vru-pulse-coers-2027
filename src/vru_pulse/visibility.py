"""Ambient frame luminance, headlight glare, and motion/rain blur analysis."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .config import (
    BLUR_LAPLACIAN_THRESHOLD,
    DUSK_LUMINANCE_THRESHOLD,
    GLARE_RATIO_THRESHOLD,
    LOW_LUMINANCE_THRESHOLD,
)


@dataclass(frozen=True)
class VisibilityMetrics:
    """Quantitative visibility assessment for a road video frame."""

    mean_luminance: float
    dark_pixel_ratio: float
    glare_ratio: float
    blur_laplacian_var: float
    lighting_condition: str
    visibility_risk_score: float
    visibility_rating: str


def analyze_frame_visibility(frame_bgr: np.ndarray) -> VisibilityMetrics:
    """Measure luminance, night glare bloom, and edge sharpness on a BGR image."""
    if frame_bgr is None or frame_bgr.size == 0:
        raise ValueError("Input frame is empty.")

    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    mean_luminance = float(np.mean(gray))
    dark_pixel_ratio = float(np.mean(gray < 45))
    saturated_ratio = float(np.mean(gray > 240))
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Bright hotspots on dark backgrounds cause oncoming headlight bloom that hides VRUs.
    is_low_light = mean_luminance < DUSK_LUMINANCE_THRESHOLD
    glare_ratio = saturated_ratio if is_low_light else max(0.0, saturated_ratio - 0.15) * 0.25

    if blur_var < BLUR_LAPLACIAN_THRESHOLD and mean_luminance < 140.0:
        lighting_condition = "Rain/Blur"
    elif mean_luminance < LOW_LUMINANCE_THRESHOLD:
        lighting_condition = "Night"
    elif mean_luminance < DUSK_LUMINANCE_THRESHOLD:
        lighting_condition = "Dusk"
    else:
        lighting_condition = "Day"

    # Weighted risk index [0.0, 1.0]: darkness + dark-scene glare + motion/rain blur.
    # Sharp oncoming headlights in pitch darkness still yield high invisibility risk even
    # when blur_risk is 0, so we take the max of full weighted risk and low-light dominance.
    darkness_risk = float(np.clip((120.0 - mean_luminance) / 95.0, 0.0, 1.0))
    glare_risk = float(np.clip(glare_ratio / (GLARE_RATIO_THRESHOLD * 3.0), 0.0, 1.0))
    blur_risk = float(np.clip((BLUR_LAPLACIAN_THRESHOLD - blur_var) / BLUR_LAPLACIAN_THRESHOLD, 0.0, 1.0))

    combined_risk = 0.55 * darkness_risk + 0.25 * glare_risk + 0.20 * blur_risk
    dark_glare_floor = 0.72 * darkness_risk + 0.28 * glare_risk
    visibility_risk_score = round(
        float(np.clip(max(combined_risk, dark_glare_floor), 0.0, 1.0)),
        3,
    )

    if visibility_risk_score >= 0.65:
        visibility_rating = "High Invisibility Risk"
    elif visibility_risk_score >= 0.35:
        visibility_rating = "Moderate Low-Light Risk"
    else:
        visibility_rating = "Adequate Visibility"

    return VisibilityMetrics(
        mean_luminance=round(mean_luminance, 2),
        dark_pixel_ratio=round(dark_pixel_ratio, 4),
        glare_ratio=round(glare_ratio, 4),
        blur_laplacian_var=round(blur_var, 2),
        lighting_condition=lighting_condition,
        visibility_risk_score=visibility_risk_score,
        visibility_rating=visibility_rating,
    )
