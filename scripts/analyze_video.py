"""CLI runner for YOLOv8 + OpenCV video analysis into SQLite."""

from __future__ import annotations

import argparse

from vru_pulse.config import DB_PATH
from vru_pulse.cv_analyzer import analyze_video_file
from vru_pulse.database import DatabaseManager


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a road video clip for VRU conflicts.")
    parser.add_argument("--video", required=True, help="Path to .mp4 / .avi / .mov video file.")
    parser.add_argument("--corridor", default="CORR_TN_TARAMANI", help="Target corridor_id in SQLite.")
    parser.add_argument("--stride", type=int, default=2, help="Process every Nth frame.")
    parser.add_argument("--conf", type=float, default=0.25, help="YOLO detection confidence threshold.")
    parser.add_argument("--max-frames", type=int, default=300, help="Maximum processed frames.")
    parser.add_argument(
        "--pilot-phase",
        default="Baseline",
        choices=["Baseline", "Post-Intervention", "Monitoring"],
        help="Pilot phase tag for before-vs-after SQL comparison.",
    )
    parser.add_argument("--db-path", default=str(DB_PATH), help="Path to SQLite DB file.")
    args = parser.parse_args()

    db = DatabaseManager(args.db_path)
    db.init_db(reset=False)
    result = analyze_video_file(
        video_path=args.video,
        corridor_id=args.corridor,
        db=db,
        frame_stride=args.stride,
        conf_threshold=args.conf,
        max_frames=args.max_frames,
        pilot_phase=args.pilot_phase,
    )
    print(f"Session ID       : {result.session_id}")
    print(f"Corridor         : {result.corridor_id}")
    print(f"Frames Analyzed  : {result.frames_analyzed}")
    print(f"Events Logged    : {result.events_logged}")
    print(f"Dominant Light   : {result.dominant_lighting} (Lum={result.avg_luminance}, Glare={result.avg_glare_ratio})")
    print(f"Visibility Rating: {result.visibility_rating}")
    print(f"Avg Latency (ms) : {result.avg_latency_ms}")
    print(f"Custom Helmet CV : {result.using_custom_helmet_model}")
    if result.keyframe_paths:
        print("Saved Keyframes  :", ", ".join(str(p) for p in result.keyframe_paths))


if __name__ == "__main__":
    main()
