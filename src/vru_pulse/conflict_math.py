"""Pure-Python geometric VRU rider pairing, close-pass proximity, and TTC risk logic."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from .config import CLOSE_PASS_GAP_NORM, CROSSING_CONFLICT_GAP_NORM, TTC_ALERT_SEC


@dataclass(frozen=True)
class BoxDetection:
    """Single object detection in pixel xyxy coordinates."""

    track_id: int | None
    class_name: str
    confidence: float
    xyxy: tuple[float, float, float, float]

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.xyxy
        return ((x1 + x2) * 0.5, (y1 + y2) * 0.5)

    @property
    def width(self) -> float:
        return max(0.0, self.xyxy[2] - self.xyxy[0])

    @property
    def height(self) -> float:
        return max(0.0, self.xyxy[3] - self.xyxy[1])


@dataclass
class RiderGroup:
    """Motorcycle paired with overlapping rider person boxes."""

    motorcycle: BoxDetection
    riders: list[BoxDetection]

    @property
    def is_triple_riding(self) -> bool:
        return len(self.riders) >= 3


@dataclass(frozen=True)
class ConflictObservation:
    """Detected Theme 02 VRU conflict ready for annotation and SQL logging."""

    vru_type: str
    conflict_type: str
    severity_score: float
    min_gap_norm: float | None
    ttc_proxy_sec: float | None
    helmet_status: str
    confidence: float
    vru_box: tuple[float, float, float, float]
    other_box: tuple[float, float, float, float] | None
    notes: str
    clearance_m: float | None = None
    rel_speed_kmh: float | None = None


def box_edge_distance(
    box_a: tuple[float, float, float, float],
    box_b: tuple[float, float, float, float],
) -> float:
    """Return shortest Euclidean distance between two axis-aligned boxes (0 if overlapping)."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    dx = max(0.0, max(ax1 - bx2, bx1 - ax2))
    dy = max(0.0, max(ay1 - by2, by1 - ay2))
    return math.hypot(dx, dy)


def _are_same_depth_plane(
    box_a: tuple[float, float, float, float],
    box_b: tuple[float, float, float, float],
    frame_h: int,
) -> bool:
    """Guard against 2D perspective false positives using foot/tire y2 and scale alignment."""
    ah = max(1.0, box_a[3] - box_a[1])
    bh = max(1.0, box_b[3] - box_b[1])
    if max(ah, bh) / min(ah, bh) > 3.8:
        return False
    y2_diff = abs(box_a[3] - box_b[3])
    return y2_diff <= max(0.50 * min(ah, bh), 0.055 * frame_h)


def _is_rider_on_motorcycle(person: BoxDetection, moto: BoxDetection) -> bool:
    """Check whether a person box is seated on or immediately straddling a motorcycle."""
    px, py = person.center
    mx1, my1, mx2, my2 = moto.xyxy
    mw = moto.width
    mh = moto.height
    if mw <= 1.0 or mh <= 1.0:
        return False

    x_ok = (mx1 - 0.25 * mw) <= px <= (mx2 + 0.25 * mw)
    # Riders' centers typically sit above or within the upper/middle bike frame.
    y_ok = (my1 - 0.65 * mh) <= py <= (my2 + 0.15 * mh)
    horizontal_overlap = min(person.xyxy[2], mx2) - max(person.xyxy[0], mx1)
    return x_ok and y_ok and horizontal_overlap > -0.15 * mw


def pair_riders_and_motorcycles(
    persons: list[BoxDetection],
    motorcycles: list[BoxDetection],
) -> tuple[list[RiderGroup], list[BoxDetection]]:
    """Separate motorcycle riders from standalone pedestrians."""
    groups = [RiderGroup(motorcycle=m, riders=[]) for m in motorcycles]
    pedestrians: list[BoxDetection] = []

    for person in persons:
        best_idx: int | None = None
        best_dist = float("inf")
        for idx, group in enumerate(groups):
            if _is_rider_on_motorcycle(person, group.motorcycle):
                dist = box_edge_distance(person.xyxy, group.motorcycle.xyxy)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = idx
        if best_idx is not None:
            groups[best_idx].riders.append(person)
        else:
            pedestrians.append(person)

    return groups, pedestrians


def classify_headgear_heuristic(head_crop_bgr: np.ndarray) -> str:
    """Preview-only headgear check when no custom YOLO helmet model is present.

    Returns 'Unknown' on dark, tiny, or blurry crops to obey CoERS Rule 02
    rather than guessing.
    """
    if head_crop_bgr is None or head_crop_bgr.size == 0:
        return "Unknown"
    h, w = head_crop_bgr.shape[:2]
    if h < 18 or w < 18:
        return "Unknown"

    gray = cv2.cvtColor(head_crop_bgr, cv2.COLOR_BGR2GRAY)
    if float(np.mean(gray)) < 40.0:
        return "Unknown"

    # Helmets typically present smoother curved shells (lower fine texture variance)
    # than uncovered hair, or high-visibility bright shells (white/yellow/red/blue).
    hsv = cv2.cvtColor(head_crop_bgr, cv2.COLOR_BGR2HSV)
    bright_shell_ratio = float(np.mean((hsv[:, :, 1] > 70) & (hsv[:, :, 2] > 90)))
    white_shell_ratio = float(np.mean((hsv[:, :, 1] < 45) & (hsv[:, :, 2] > 180)))
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    if bright_shell_ratio > 0.28 or white_shell_ratio > 0.35:
        return "Helmet"
    if lap_var > 420.0:
        return "No-Helmet"
    return "Unknown"


def estimate_ttc_proxy(
    current_gap_norm: float,
    prev_gap_norm: float | None,
    dt_sec: float,
) -> float | None:
    """Estimate closing time proxy in seconds from consecutive normalized gap readings."""
    if prev_gap_norm is None or dt_sec <= 0.0:
        return None
    closing_rate = (prev_gap_norm - current_gap_norm) / dt_sec
    if closing_rate <= 0.005:
        return None
    return round(min(15.0, current_gap_norm / closing_rate), 2)


def evaluate_vru_conflicts(
    rider_groups: list[RiderGroup],
    pedestrians: list[BoxDetection],
    four_wheelers: list[BoxDetection],
    frame_shape: tuple[int, int],
    visibility_risk_score: float,
    prev_pair_gaps: dict[tuple[str, int, int], float] | None = None,
    dt_sec: float = 0.1,
    helmet_predictions: dict[int, str] | None = None,
    roi_y_min_norm: float = 0.08,
    roi_y_max_norm: float = 0.98,
) -> tuple[list[ConflictObservation], dict[tuple[str, int, int], float]]:
    """Evaluate frame detections for Theme 02 close-passes, crossing risks, and compliance."""
    frame_h, frame_w = frame_shape
    frame_diag = math.hypot(frame_w, frame_h) or 1.0
    prev_gaps = prev_pair_gaps or {}
    next_gaps: dict[tuple[str, int, int], float] = {}
    observations: list[ConflictObservation] = []
    helmet_map = helmet_predictions or {}

    all_motor_vehicles = [g.motorcycle for g in rider_groups] + four_wheelers

    # 1. Evaluate Two-Wheeler Riders (Close-pass for all 2W; helmet/triple-riding for motorcycles only)
    for g_idx, group in enumerate(rider_groups):
        moto = group.motorcycle
        m_id = moto.track_id if moto.track_id is not None else -(g_idx + 1)
        is_motorized_2w = moto.class_name == "motorcycle"

        helmet_status = "Not-Applicable"
        if is_motorized_2w:
            helmet_status = "Unknown"
            for r in group.riders:
                if r.track_id is not None and r.track_id in helmet_map:
                    helmet_status = helmet_map[r.track_id]
                    break

            if group.is_triple_riding:
                observations.append(
                    ConflictObservation(
                        vru_type="Two-Wheeler",
                        conflict_type="Triple-Riding",
                        severity_score=round(min(1.0, 0.55 + 0.25 * visibility_risk_score), 3),
                        min_gap_norm=None,
                        ttc_proxy_sec=None,
                        helmet_status=helmet_status,
                        confidence=moto.confidence,
                        vru_box=moto.xyxy,
                        other_box=None,
                        notes=f"{len(group.riders)} person boxes associated with motorcycle.",
                    )
                )
            elif helmet_status == "No-Helmet":
                observations.append(
                    ConflictObservation(
                        vru_type="Two-Wheeler",
                        conflict_type="No-Helmet-Preview",
                        severity_score=round(min(1.0, 0.45 + 0.25 * visibility_risk_score), 3),
                        min_gap_norm=None,
                        ttc_proxy_sec=None,
                        helmet_status="No-Helmet",
                        confidence=moto.confidence,
                        vru_box=moto.xyxy,
                        other_box=None,
                        notes="Motorized 2W rider headgear classified as uncovered (Rule-02 preview heuristic).",
                    )
                )

        # Check lateral/longitudinal close-pass with cars, buses, and trucks on the same depth plane
        for f_idx, fw in enumerate(four_wheelers):
            f_id = fw.track_id if fw.track_id is not None else -(1000 + f_idx)
            if not _are_same_depth_plane(moto.xyxy, fw.xyxy, frame_h):
                continue

            gap_norm = box_edge_distance(moto.xyxy, fw.xyxy) / frame_diag
            key = ("2W", m_id, f_id)
            next_gaps[key] = gap_norm
            ttc = estimate_ttc_proxy(gap_norm, prev_gaps.get(key), dt_sec)

            if gap_norm <= CLOSE_PASS_GAP_NORM or (ttc is not None and ttc <= TTC_ALERT_SEC):
                proximity_component = max(0.0, 1.0 - (gap_norm / max(CLOSE_PASS_GAP_NORM, 1e-4)))
                heavy_bonus = 0.15 if fw.class_name in {"bus", "truck"} else 0.0
                ttc_bonus = 0.15 if (ttc is not None and ttc <= TTC_ALERT_SEC) else 0.0
                severity = round(
                    min(1.0, 0.40 + 0.35 * proximity_component + 0.15 * visibility_risk_score + heavy_bonus + ttc_bonus),
                    3,
                )
                observations.append(
                    ConflictObservation(
                        vru_type="Two-Wheeler",
                        conflict_type="Close-Pass",
                        severity_score=severity,
                        min_gap_norm=round(gap_norm, 4),
                        ttc_proxy_sec=ttc,
                        helmet_status=helmet_status,
                        confidence=round(min(moto.confidence, fw.confidence), 3),
                        vru_box=moto.xyxy,
                        other_box=fw.xyxy,
                        notes=f"Close pass between motorcycle and {fw.class_name} (norm gap={gap_norm:.3f}).",
                    )
                )

    # 2. Evaluate Pedestrians (Crossing conflicts & night invisibility exposure)
    for p_idx, ped in enumerate(pedestrians):
        p_id = ped.track_id if ped.track_id is not None else -(2000 + p_idx)
        _, py = ped.center
        # Restrict evaluation to configured road carriageway band and non-artifact boxes
        if py < roi_y_min_norm * frame_h or py > roi_y_max_norm * frame_h or ped.height < 16:
            continue

        ped_conflict_logged = False
        for v_idx, veh in enumerate(all_motor_vehicles):
            v_id = veh.track_id if veh.track_id is not None else -(3000 + v_idx)
            if not _are_same_depth_plane(ped.xyxy, veh.xyxy, frame_h):
                continue

            gap_norm = box_edge_distance(ped.xyxy, veh.xyxy) / frame_diag
            key = ("PED", p_id, v_id)
            next_gaps[key] = gap_norm
            ttc = estimate_ttc_proxy(gap_norm, prev_gaps.get(key), dt_sec)

            if gap_norm <= CROSSING_CONFLICT_GAP_NORM or (ttc is not None and ttc <= TTC_ALERT_SEC):
                proximity_component = max(0.0, 1.0 - (gap_norm / max(CROSSING_CONFLICT_GAP_NORM, 1e-4)))
                severity = round(
                    min(1.0, 0.45 + 0.35 * proximity_component + 0.20 * visibility_risk_score),
                    3,
                )
                observations.append(
                    ConflictObservation(
                        vru_type="Pedestrian",
                        conflict_type="Crossing-Conflict",
                        severity_score=severity,
                        min_gap_norm=round(gap_norm, 4),
                        ttc_proxy_sec=ttc,
                        helmet_status="Not-Applicable",
                        confidence=round(min(ped.confidence, veh.confidence), 3),
                        vru_box=ped.xyxy,
                        other_box=veh.xyxy,
                        notes=f"Pedestrian conflict near {veh.class_name} (norm gap={gap_norm:.3f}).",
                    )
                )
                ped_conflict_logged = True

        if not ped_conflict_logged and visibility_risk_score >= 0.42:
            observations.append(
                ConflictObservation(
                    vru_type="Pedestrian",
                    conflict_type="Low-Visibility-Exposure",
                    severity_score=round(min(1.0, 0.30 + 0.50 * visibility_risk_score), 3),
                    min_gap_norm=None,
                    ttc_proxy_sec=None,
                    helmet_status="Not-Applicable",
                    confidence=ped.confidence,
                    vru_box=ped.xyxy,
                    other_box=None,
                    notes="Pedestrian detected in low-light / glare visibility conditions.",
                )
            )

    return observations, next_gaps


class SimpleTrackAssigner:
    """Lightweight IoU + centroid tracker that preserves low-light/strided detections."""

    def __init__(self, max_dist_px: float = 90.0, max_missed: int = 8) -> None:
        self._next_id = 1
        self._tracks: dict[int, tuple[str, tuple[float, float, float, float], int]] = {}
        self._max_dist_px = max_dist_px
        self._max_missed = max_missed

    def update(self, detections: list[BoxDetection]) -> list[BoxDetection]:
        """Match incoming detections to active tracks by class + IoU/centroid distance."""
        assigned: list[BoxDetection] = []
        used_track_ids: set[int] = set()

        for det in detections:
            best_tid: int | None = None
            best_score = float("inf")
            cx, cy = det.center
            for tid, (cls_name, prev_box, _) in self._tracks.items():
                if tid in used_track_ids or cls_name != det.class_name:
                    continue
                px = (prev_box[0] + prev_box[2]) * 0.5
                py = (prev_box[1] + prev_box[3]) * 0.5
                dist = math.hypot(cx - px, cy - py)
                if dist <= self._max_dist_px and dist < best_score:
                    best_score = dist
                    best_tid = tid

            if best_tid is None:
                best_tid = self._next_id
                self._next_id += 1
            used_track_ids.add(best_tid)
            self._tracks[best_tid] = (det.class_name, det.xyxy, 0)
            assigned.append(
                BoxDetection(
                    track_id=best_tid,
                    class_name=det.class_name,
                    confidence=det.confidence,
                    xyxy=det.xyxy,
                )
            )

        stale: list[int] = []
        for tid, (cls_name, box, missed) in list(self._tracks.items()):
            if tid not in used_track_ids:
                if missed + 1 > self._max_missed:
                    stale.append(tid)
                else:
                    self._tracks[tid] = (cls_name, box, missed + 1)
        for tid in stale:
            self._tracks.pop(tid, None)

        return assigned
