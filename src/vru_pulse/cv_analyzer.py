"""YOLOv8 + OpenCV video analysis pipeline for two-wheeler & pedestrian conflicts."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import cv2
import numpy as np

from .calibration import (
    HomographyCalibrator,
    compute_clearance_and_speed,
    estimate_meters_per_pixel,
)
from .config import (
    COCO_CLASSES,
    CUSTOM_DETECTOR_MODEL_PATH,
    CUSTOM_HELMET_MODEL_PATH,
    DEFAULT_CONFIDENCE,
    DEFAULT_YOLO_MODEL,
    MODELS_DIR,
    MOTORIZED_FOUR_PLUS_WHEELER,
    OUTPUTS_DIR,
)
from .conflict_math import (
    BoxDetection,
    ConflictObservation,
    SimpleTrackAssigner,
    box_edge_distance,
    classify_headgear_heuristic,
    evaluate_vru_conflicts,
    pair_riders_and_motorcycles,
)
from .database import DatabaseManager
from .visibility import VisibilityMetrics, analyze_frame_visibility


@dataclass
class VideoAnalysisResult:
    """Summary returned after analyzing a road video file."""

    session_id: int
    corridor_id: str
    source_name: str
    frames_analyzed: int
    events_logged: int
    avg_luminance: float
    avg_glare_ratio: float
    dominant_lighting: str
    visibility_rating: str
    avg_latency_ms: float
    output_video_path: Path | None
    keyframe_paths: list[Path]
    using_custom_helmet_model: bool


def _normalize_detector_class(raw_name: str) -> str | None:
    """Map COCO or custom Indian YOLO class labels (IDD/Roboflow) to canonical VRU-Pulse names."""
    name = raw_name.strip().lower().replace("-", "_").replace(" ", "_")
    if name in {"person", "pedestrian", "rider", "motorcyclist"}:
        return "person"
    if name in {"motorcycle", "motorbike", "two_wheeler", "scooter", "moped"}:
        return "motorcycle"
    if name == "bicycle":
        return "bicycle"
    if name in {"autorickshaw", "auto_rickshaw", "e_rickshaw", "rickshaw", "auto"}:
        return "autorickshaw"
    if name in {"car", "bus", "truck"}:
        return name
    return None


def _build_class_id_map(detector: Any) -> dict[int, str]:
    """Extract dynamic class ID -> canonical name map from loaded YOLO weights."""
    names = getattr(detector, "names", None)
    if isinstance(names, dict):
        mapped = {int(k): v for k, raw in names.items() if (v := _normalize_detector_class(str(raw))) is not None}
        if mapped:
            return mapped
    elif isinstance(names, (list, tuple)):
        mapped = {idx: v for idx, raw in enumerate(names) if (v := _normalize_detector_class(str(raw))) is not None}
        if mapped:
            return mapped
    return dict(COCO_CLASSES)


def _load_yolo_models() -> tuple[Any, Any | None]:
    """Load custom Indian multi-class weights if dropped in models/, else COCO YOLOv8n + helmet clf."""
    import os

    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("MKL_NUM_THREADS", "2")
    cv2.setNumThreads(1)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    yolo_cfg_dir = MODELS_DIR / ".ultralytics"
    yolo_cfg_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("YOLO_CONFIG_DIR", str(yolo_cfg_dir))

    import torch
    from ultralytics import YOLO

    if torch.get_num_threads() > 2:
        torch.set_num_threads(2)

    local_weights = MODELS_DIR / DEFAULT_YOLO_MODEL
    if CUSTOM_DETECTOR_MODEL_PATH.exists():
        model_ref = str(CUSTOM_DETECTOR_MODEL_PATH)
    elif local_weights.exists():
        model_ref = str(local_weights)
    else:
        model_ref = DEFAULT_YOLO_MODEL
    detector = YOLO(model_ref)

    helmet_model = None
    if CUSTOM_HELMET_MODEL_PATH.exists():
        helmet_model = YOLO(str(CUSTOM_HELMET_MODEL_PATH))
    return detector, helmet_model


def _open_video_writer(
    out_path: Path,
    fps: float,
    width: int,
    height: int,
) -> cv2.VideoWriter | None:
    """Open an MP4 VideoWriter cleanly using mp4v (avoids OpenH264 DLL stderr noise)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, max(1.0, fps), (width, height))
    if writer.isOpened():
        return writer
    writer.release()
    return None


def _draw_overlays(
    frame: np.ndarray,
    detections: list[BoxDetection],
    observations: list[ConflictObservation],
    vis: VisibilityMetrics,
    meters_per_px: float | None = None,
) -> np.ndarray:
    """Render color-coded bounding boxes, conflict vectors, and visibility HUD."""
    canvas = frame.copy()
    color_map = {
        "person": (60, 220, 120),
        "motorcycle": (0, 200, 255),
        "bicycle": (180, 220, 60),
        "autorickshaw": (0, 165, 255),
        "car": (220, 140, 50),
        "bus": (200, 90, 40),
        "truck": (180, 70, 40),
    }

    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det.xyxy]
        color = color_map.get(det.class_name, (200, 200, 200))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
        tag = f"{det.class_name}"
        if det.track_id is not None:
            tag = f"{tag} #{det.track_id}"
        cv2.putText(
            canvas,
            tag,
            (x1, max(16, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            color,
            1,
            cv2.LINE_AA,
        )

    for obs in observations:
        vx1, vy1, vx2, vy2 = [int(v) for v in obs.vru_box]
        cv2.rectangle(canvas, (vx1, vy1), (vx2, vy2), (0, 40, 255), 3)
        if obs.other_box is not None:
            ox1, oy1, ox2, oy2 = [int(v) for v in obs.other_box]
            vc = ((vx1 + vx2) // 2, (vy1 + vy2) // 2)
            oc = ((ox1 + ox2) // 2, (oy1 + oy2) // 2)
            cv2.line(canvas, vc, oc, (0, 0, 255), 2)
        if obs.clearance_m is not None:
            speed_part = f" | {obs.rel_speed_kmh:.0f} km/h" if obs.rel_speed_kmh else ""
            alert = f"{obs.conflict_type} (~{obs.clearance_m:.1f}m{speed_part})"
        else:
            alert = f"{obs.conflict_type} ({obs.severity_score:.2f})"
        cv2.putText(
            canvas,
            alert,
            (vx1, min(canvas.shape[0] - 10, vy2 + 18)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (0, 40, 255),
            2,
            cv2.LINE_AA,
        )

    # Top-left HUD badge
    scale_tag = f" | Scale: {meters_per_px*100:.1f} cm/px" if meters_per_px else ""
    hud_lines = [
        f"Lighting: {vis.lighting_condition} | Lum: {vis.mean_luminance:.0f}/255 | Glare: {vis.glare_ratio:.3f}",
        f"Visibility: {vis.visibility_rating} | Alerts: {len(observations)}{scale_tag}",
    ]
    cv2.rectangle(canvas, (8, 8), (585, 58), (20, 24, 32), -1)
    for idx, text in enumerate(hud_lines):
        cv2.putText(
            canvas,
            text,
            (16, 28 + idx * 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            (240, 244, 248),
            1,
            cv2.LINE_AA,
        )
    return canvas


def analyze_video_file(
    video_path: Path | str,
    corridor_id: str,
    db: DatabaseManager,
    frame_stride: int = 2,
    conf_threshold: float = DEFAULT_CONFIDENCE,
    enable_helmet_preview: bool = True,
    max_frames: int | None = 300,
    save_annotated_video: bool = True,
    roi_y_min_norm: float = 0.08,
    roi_y_max_norm: float = 0.98,
    pilot_phase: str = "Baseline",
    homography: HomographyCalibrator | None = None,
    calibration_mode: str | None = None,
) -> VideoAnalysisResult:
    """Run YOLOv8 + OpenCV visibility/conflict analysis and log results to SQLite."""
    src_path = Path(video_path)
    if not src_path.exists():
        raise FileNotFoundError(f"Video not found: {src_path}")

    cap = cv2.VideoCapture(str(src_path))
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open video stream: {src_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    stride = max(1, int(frame_stride))

    detector, helmet_model = _load_yolo_models()
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = int(time.time())
    out_video_path = OUTPUTS_DIR / f"annotated_{src_path.stem}_{stamp}.mp4"
    writer = _open_video_writer(out_video_path, fps / stride, width, height) if save_annotated_video else None

    class_id_map = _build_class_id_map(detector)
    target_classes = list(class_id_map.keys())
    tracker = SimpleTrackAssigner()
    prev_gaps: dict[tuple[str, int, int], float] = {}
    prev_gaps_m: dict[tuple[str, str, int], float] = {}
    cal_mode = calibration_mode or (homography.mode_label if homography else "Auto-Scale (3.5m Lane)")
    cooldown_sec = 1.5
    last_logged: dict[tuple[str, str, int], float] = {}

    luminance_samples: list[float] = []
    glare_samples: list[float] = []
    vis_risk_samples: list[float] = []
    lighting_votes: dict[str, int] = {}
    latencies_ms: list[float] = []
    pending_events: list[dict[str, Any]] = []
    top_keyframes: list[tuple[float, int, np.ndarray]] = []

    frame_idx = 0
    processed_count = 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame_idx % stride != 0:
                frame_idx += 1
                continue
            if max_frames is not None and processed_count >= max_frames:
                break

            t0 = time.perf_counter()
            vis = analyze_frame_visibility(frame)
            luminance_samples.append(vis.mean_luminance)
            glare_samples.append(vis.glare_ratio)
            vis_risk_samples.append(vis.visibility_risk_score)
            lighting_votes[vis.lighting_condition] = lighting_votes.get(vis.lighting_condition, 0) + 1

            results = detector.predict(
                frame,
                classes=target_classes,
                conf=conf_threshold,
                imgsz=640,
                verbose=False,
            )

            raw_detections: list[BoxDetection] = []
            if results and results[0].boxes is not None:
                boxes = results[0].boxes
                xyxy_list = boxes.xyxy.cpu().numpy()
                cls_list = boxes.cls.cpu().numpy().astype(int)
                conf_list = boxes.conf.cpu().numpy()

                for xyxy, cls_id, conf in zip(xyxy_list, cls_list, conf_list):
                    cls_name = class_id_map.get(int(cls_id))
                    if cls_name is None:
                        continue
                    raw_detections.append(
                        BoxDetection(
                            track_id=None,
                            class_name=cls_name,
                            confidence=float(conf),
                            xyxy=(float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])),
                        )
                    )
            detections = tracker.update(raw_detections)

            persons = [d for d in detections if d.class_name == "person"]
            motorcycles = [d for d in detections if d.class_name in {"motorcycle", "bicycle"}]
            four_wheelers = [d for d in detections if d.class_name in MOTORIZED_FOUR_PLUS_WHEELER]

            rider_groups, pedestrians = pair_riders_and_motorcycles(persons, motorcycles)

            helmet_predictions: dict[int, str] = {}
            if enable_helmet_preview:
                for group in rider_groups:
                    if group.motorcycle.class_name != "motorcycle":
                        continue
                    for rider in group.riders:
                        if rider.track_id is None:
                            continue
                        rx1, ry1, rx2, ry2 = [int(v) for v in rider.xyxy]
                        rw = max(1, rx2 - rx1)
                        rh = max(1, ry2 - ry1)
                        pad_x = int(0.10 * rw)
                        head_y1 = max(0, ry1 - int(0.05 * rh))
                        head_y2 = min(height, ry1 + max(20, int(rh * 0.36)))
                        crop = frame[head_y1:head_y2, max(0, rx1 - pad_x):min(width, rx2 + pad_x)]
                        if helmet_model is not None and crop.size > 0:
                            if crop.shape[0] < 18 or crop.shape[1] < 18:
                                helmet_predictions[rider.track_id] = "Unknown"
                            else:
                                h_res = helmet_model.predict(crop, conf=0.35, verbose=False)
                                pred_label = "Unknown"
                                if h_res and getattr(h_res[0], "probs", None) is not None:
                                    probs = h_res[0].probs
                                    if float(probs.top1conf) >= 0.65:
                                        cls_name = str(h_res[0].names.get(int(probs.top1), "Unknown")).lower()
                                        pred_label = "No-Helmet" if "no" in cls_name or "without" in cls_name else "Helmet"
                                elif h_res and h_res[0].boxes is not None and len(h_res[0].boxes) > 0:
                                    cls_idx = int(h_res[0].boxes.cls[0].item())
                                    label = str(h_res[0].names.get(cls_idx, "Unknown")).lower()
                                    pred_label = "No-Helmet" if "no" in label or "without" in label else "Helmet"
                                helmet_predictions[rider.track_id] = pred_label
                        else:
                            helmet_predictions[rider.track_id] = classify_headgear_heuristic(crop)

            timestamp_sec = round(frame_idx / max(fps, 1.0), 2)
            dt_sec = stride / max(fps, 1.0)
            observations, prev_gaps = evaluate_vru_conflicts(
                rider_groups=rider_groups,
                pedestrians=pedestrians,
                four_wheelers=four_wheelers,
                frame_shape=(height, width),
                visibility_risk_score=vis.visibility_risk_score,
                prev_pair_gaps=prev_gaps,
                dt_sec=dt_sec,
                helmet_predictions=helmet_predictions,
                roi_y_min_norm=roi_y_min_norm,
                roi_y_max_norm=roi_y_max_norm,
            )

            meters_per_px = estimate_meters_per_pixel(detections, width)
            enriched_observations: list[ConflictObservation] = []
            for obs in observations:
                bucket = int(obs.vru_box[0] // 80)
                pair_m_key = (obs.conflict_type, obs.vru_type, bucket)
                edge_px = box_edge_distance(obs.vru_box, obs.other_box) if obs.other_box is not None else None
                clr_m, spd_kmh = compute_clearance_and_speed(
                    vru_box=obs.vru_box,
                    other_box=obs.other_box,
                    edge_dist_px=edge_px,
                    prev_gap_m=prev_gaps_m.get(pair_m_key),
                    dt_sec=dt_sec,
                    meters_per_px=meters_per_px,
                    homography=homography,
                )
                if clr_m is not None:
                    prev_gaps_m[pair_m_key] = clr_m
                enriched_observations.append(
                    ConflictObservation(
                        vru_type=obs.vru_type,
                        conflict_type=obs.conflict_type,
                        severity_score=obs.severity_score,
                        min_gap_norm=obs.min_gap_norm,
                        ttc_proxy_sec=obs.ttc_proxy_sec,
                        helmet_status=obs.helmet_status,
                        confidence=obs.confidence,
                        vru_box=obs.vru_box,
                        other_box=obs.other_box,
                        notes=obs.notes,
                        clearance_m=clr_m,
                        rel_speed_kmh=spd_kmh,
                    )
                )
            observations = enriched_observations

            # Deduplicate contiguous frame alerts into clean incident episodes for SQL
            for obs in observations:
                bucket = int(obs.vru_box[0] // 80)
                dedup_key = (obs.conflict_type, obs.vru_type, bucket)
                if timestamp_sec - last_logged.get(dedup_key, -999.0) >= cooldown_sec:
                    last_logged[dedup_key] = timestamp_sec
                    pending_events.append(
                        {
                            "corridor_id": corridor_id,
                            "frame_idx": frame_idx,
                            "timestamp_sec": timestamp_sec,
                            "lighting_condition": vis.lighting_condition,
                            "vru_type": obs.vru_type,
                            "conflict_type": obs.conflict_type,
                            "severity_score": obs.severity_score,
                            "min_gap_norm": obs.min_gap_norm,
                            "clearance_m": obs.clearance_m,
                            "rel_speed_kmh": obs.rel_speed_kmh,
                            "ttc_proxy_sec": obs.ttc_proxy_sec,
                            "luminance_score": vis.mean_luminance,
                            "glare_ratio": vis.glare_ratio,
                            "helmet_status": obs.helmet_status,
                            "detector_confidence": obs.confidence,
                            "source_mode": "CV_VIDEO",
                            "notes": obs.notes,
                        }
                    )

            if writer is not None or observations:
                annotated = _draw_overlays(frame, detections, observations, vis, meters_per_px=meters_per_px)
                if writer is not None:
                    writer.write(annotated)
                if observations:
                    peak_sev = max(o.severity_score for o in observations)
                    if len(top_keyframes) < 4 or peak_sev > top_keyframes[-1][0]:
                        top_keyframes.append((peak_sev, frame_idx, annotated))
                        top_keyframes.sort(key=lambda item: item[0], reverse=True)
                        top_keyframes = top_keyframes[:4]
            del results

            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            processed_count += 1
            frame_idx += 1
    finally:
        cap.release()
        if writer is not None:
            writer.release()

    avg_lum = round(float(np.mean(luminance_samples)) if luminance_samples else 0.0, 2)
    avg_glare = round(float(np.mean(glare_samples)) if glare_samples else 0.0, 4)
    avg_vis_risk = float(np.mean(vis_risk_samples)) if vis_risk_samples else 0.0
    dominant_lighting = max(lighting_votes, key=lighting_votes.get) if lighting_votes else "Day"
    vis_rating = (
        "High Invisibility Risk"
        if avg_vis_risk >= 0.65
        else ("Moderate Low-Light Risk" if avg_vis_risk >= 0.35 else "Adequate Visibility")
    )
    avg_latency = round(float(np.mean(latencies_ms)) if latencies_ms else 0.0, 2)

    session_id = db.insert_session(
        corridor_id=corridor_id,
        source_name=src_path.name,
        source_mode="CV_VIDEO",
        lighting_condition=dominant_lighting,
        frames_analyzed=processed_count,
        fps=round(fps, 2),
        avg_luminance=avg_lum,
        avg_glare_ratio=avg_glare,
        visibility_rating=vis_rating,
        pilot_phase=pilot_phase,
        calibration_mode=cal_mode,
    )

    for ev in pending_events:
        ev["session_id"] = session_id
    logged_count = db.insert_events(pending_events)
    db.refresh_interventions_for_corridor(corridor_id)

    keyframe_paths: list[Path] = []
    for idx, (_, f_num, img) in enumerate(top_keyframes):
        kf_path = OUTPUTS_DIR / f"session_{session_id}_keyframe_{idx + 1}_f{f_num}.jpg"
        cv2.imwrite(str(kf_path), img)
        keyframe_paths.append(kf_path)

    return VideoAnalysisResult(
        session_id=session_id,
        corridor_id=corridor_id,
        source_name=src_path.name,
        frames_analyzed=processed_count,
        events_logged=logged_count,
        avg_luminance=avg_lum,
        avg_glare_ratio=avg_glare,
        dominant_lighting=dominant_lighting,
        visibility_rating=vis_rating,
        avg_latency_ms=avg_latency,
        output_video_path=out_video_path if writer is not None and out_video_path.exists() else None,
        keyframe_paths=keyframe_paths,
        using_custom_helmet_model=helmet_model is not None,
    )
