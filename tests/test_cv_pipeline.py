"""End-to-end verification of YOLOv8n + ByteTrack + OpenCV + SQLite video pipeline."""

from __future__ import annotations

import os
from pathlib import Path

from vru_pulse.config import MODELS_DIR

_yolo_cfg = MODELS_DIR / ".ultralytics"
_yolo_cfg.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_yolo_cfg))
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import cv2
import ultralytics

from vru_pulse.cv_analyzer import analyze_video_file
from vru_pulse.database import DatabaseManager
from vru_pulse.seed_data import seed_initial_database


def test_analyze_video_file_runs_yolov8_and_logs_sql(tmp_path) -> None:
    asset_img = Path(ultralytics.__file__).resolve().parent / "assets" / "bus.jpg"
    assert asset_img.exists()

    img = cv2.imread(str(asset_img))
    assert img is not None
    h, w = img.shape[:2]

    clip_path = tmp_path / "sample_bus_clip.mp4"
    writer = cv2.VideoWriter(str(clip_path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (w, h))
    assert writer.isOpened()
    for _ in range(6):
        writer.write(img)
    writer.release()

    db = DatabaseManager(tmp_path / "cv_e2e.db")
    seed_initial_database(db, reset=True)

    result = analyze_video_file(
        video_path=clip_path,
        corridor_id="CORR_TN_TARAMANI",
        db=db,
        frame_stride=2,
        max_frames=3,
        save_annotated_video=False,
    )

    assert result.frames_analyzed == 3
    assert result.events_logged >= 1
    assert result.avg_luminance > 0

    cv_events = db.fetch_all(
        "SELECT * FROM vru_events WHERE session_id = ? AND source_mode = 'CV_VIDEO';",
        (result.session_id,),
    )
    assert len(cv_events) == result.events_logged
    assert any(ev["vru_type"] == "Pedestrian" for ev in cv_events)

    for kf in result.keyframe_paths:
        kf.unlink(missing_ok=True)


def test_custom_helmet_classifier_runs_on_rider_crop() -> None:
    from vru_pulse.config import CUSTOM_HELMET_MODEL_PATH

    if not CUSTOM_HELMET_MODEL_PATH.exists():
        return
    model = ultralytics.YOLO(str(CUSTOM_HELMET_MODEL_PATH))
    blank = cv2.imread(str(Path(ultralytics.__file__).resolve().parent / "assets" / "bus.jpg"))
    assert blank is not None
    crop = blank[10:90, 10:90]
    res = model.predict(crop, imgsz=128, verbose=False)
    assert getattr(res[0], "probs", None) is not None
    assert float(res[0].probs.top1conf) > 0.0


def test_indian_multiclass_normalization_and_autorickshaw() -> None:
    from types import SimpleNamespace

    from vru_pulse.config import MOTORIZED_FOUR_PLUS_WHEELER
    from vru_pulse.cv_analyzer import _build_class_id_map, _normalize_detector_class

    assert "autorickshaw" in MOTORIZED_FOUR_PLUS_WHEELER
    assert _normalize_detector_class("auto_rickshaw") == "autorickshaw"
    assert _normalize_detector_class("e-rickshaw") == "autorickshaw"
    assert _normalize_detector_class("rider") == "person"
    assert _normalize_detector_class("Two Wheeler") == "motorcycle"

    fake_idd = SimpleNamespace(names={0: "person", 1: "rider", 2: "motorcycle", 3: "autorickshaw", 4: "car"})
    mapped = _build_class_id_map(fake_idd)
    assert mapped == {0: "person", 1: "person", 2: "motorcycle", 3: "autorickshaw", 4: "car"}
