"""Camera-plane pixel-to-meter calibration and relative speed estimation."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from .conflict_math import BoxDetection

# Typical physical widths (meters) used for scale estimation when 4-point homography
# points are unavailable. Explicitly flagged as approximate scale estimates (Rule 02).
REFERENCE_WIDTH_M = {
    "bus": 2.55,
    "truck": 2.40,
    "car": 1.75,
    "motorcycle": 0.78,
    "bicycle": 0.65,
    "person": 0.50,
}


@dataclass(frozen=True)
class HomographyCalibrator:
    """Projects image ground-contact points (cx, y2) onto a road-plane metric grid (meters)."""

    matrix: np.ndarray
    mode_label: str = "4-Point Road Homography"

    @classmethod
    def from_correspondences(
        cls,
        image_points_px: list[tuple[float, float]],
        lane_width_m: float = 3.5,
        stretch_length_m: float = 10.0,
    ) -> "HomographyCalibrator":
        """Build perspective transform from 4 clockwise road points -> (W x L) meters."""
        if len(image_points_px) != 4:
            raise ValueError("Exactly 4 image road points are required for homography.")
        src = np.array(image_points_px, dtype=np.float32)
        dst = np.array(
            [
                [0.0, 0.0],
                [lane_width_m, 0.0],
                [lane_width_m, stretch_length_m],
                [0.0, stretch_length_m],
            ],
            dtype=np.float32,
        )
        mat = cv2.getPerspectiveTransform(src, dst)
        return cls(matrix=mat)

    def project_point(self, px_x: float, px_y: float) -> tuple[float, float]:
        """Map one pixel coordinate (x, y) to ground-plane meters (X, Y)."""
        pt = np.array([[[px_x, px_y]]], dtype=np.float32)
        mapped = cv2.perspectiveTransform(pt, self.matrix)[0][0]
        return float(mapped[0]), float(mapped[1])

    def ground_distance_m(
        self,
        box_a: tuple[float, float, float, float],
        box_b: tuple[float, float, float, float],
    ) -> float:
        """Compute ground-plane Euclidean distance in meters between bottom centers."""
        ax = (box_a[0] + box_a[2]) * 0.5
        ay = box_a[3]
        bx = (box_b[0] + box_b[2]) * 0.5
        by = box_b[3]
        mx1, my1 = self.project_point(ax, ay)
        mx2, my2 = self.project_point(bx, by)
        return round(math.hypot(mx1 - mx2, my1 - my2), 2)


def estimate_meters_per_pixel(
    detections: list[BoxDetection],
    frame_w: int,
    fallback_lane_width_m: float = 7.0,
) -> float:
    """Estimate local meters-per-pixel scale using detected reference vehicle widths.

    Falls back to assuming the visible carriageway spans ~fallback_lane_width_m
    (e.g., a 2-lane Indian road at 3.5m/lane) when no motorized vehicles are present.
    """
    scales: list[float] = []
    for det in detections:
        ref_w = REFERENCE_WIDTH_M.get(det.class_name)
        if ref_w is not None and det.width >= 14.0:
            scales.append(ref_w / det.width)

    if scales:
        median_scale = float(np.median(scales))
    else:
        median_scale = fallback_lane_width_m / max(1.0, float(frame_w) * 0.70)

    # Clamp to physically plausible urban/highway camera ranges
    return round(float(np.clip(median_scale, 0.008, 0.12)), 5)


def compute_clearance_and_speed(
    vru_box: tuple[float, float, float, float],
    other_box: tuple[float, float, float, float] | None,
    edge_dist_px: float | None,
    prev_gap_m: float | None,
    dt_sec: float,
    meters_per_px: float,
    homography: HomographyCalibrator | None = None,
) -> tuple[float | None, float | None]:
    """Return (clearance_m, relative_closing_speed_kmh) for a VRU-vehicle pair."""
    if other_box is None or edge_dist_px is None:
        return None, None

    if homography is not None:
        clearance_m = homography.ground_distance_m(vru_box, other_box)
    else:
        clearance_m = round(max(0.0, edge_dist_px * meters_per_px), 2)

    rel_speed_kmh: float | None = None
    if prev_gap_m is not None and dt_sec > 0.0:
        closing_mps = max(0.0, (prev_gap_m - clearance_m) / dt_sec)
        if closing_mps > 0.2:
            rel_speed_kmh = round(min(140.0, closing_mps * 3.6), 1)

    return clearance_m, rel_speed_kmh
