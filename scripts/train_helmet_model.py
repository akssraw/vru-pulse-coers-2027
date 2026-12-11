"""Fine-tune YOLOv8n-cls on CC-BY-4.0 biker helmet crops and benchmark Day vs Low-Light."""

from __future__ import annotations

import argparse
import os
import shutil
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import cv2
from ultralytics import YOLO

from vru_pulse.config import CUSTOM_HELMET_MODEL_PATH, DATA_DIR, DB_PATH, MODELS_DIR, ROOT_DIR
from vru_pulse.conflict_math import classify_headgear_heuristic
from vru_pulse.database import DatabaseManager

CLS_DATASET_DIR = DATA_DIR / "training" / "helmet_cls_dataset"


def _eval_split(
    split_dir: Path,
    model: YOLO | None = None,
    conf_gate: float = 0.65,
) -> dict[str, float]:
    """Compute honest No-Helmet precision, recall, coverage, and per-crop latency."""
    tp = fp = fn = tn = unknown = 0
    latencies_ms: list[float] = []

    for label_name, is_violation in (("no_helmet", True), ("helmet", False)):
        folder = split_dir / label_name
        if not folder.exists():
            continue
        for img_path in sorted(folder.glob("*.jpg")):
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            t0 = time.perf_counter()
            if model is None:
                pred = classify_headgear_heuristic(img)
            else:
                res = model.predict(img, imgsz=128, verbose=False)
                probs = res[0].probs
                if float(probs.top1conf) < conf_gate:
                    pred = "Unknown"
                else:
                    cls_name = str(res[0].names.get(int(probs.top1), "")).lower()
                    pred = "No-Helmet" if "no" in cls_name or "without" in cls_name else "Helmet"
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

            if pred == "Unknown":
                unknown += 1
                continue
            pred_violation = pred == "No-Helmet"
            if pred_violation and is_violation:
                tp += 1
            elif pred_violation and not is_violation:
                fp += 1
            elif not pred_violation and is_violation:
                fn += 1
            else:
                tn += 1

    total_answered = tp + fp + fn + tn
    total_samples = total_answered + unknown
    precision = round((tp / max(1, tp + fp)) * 100.0, 2)
    recall = round((tp / max(1, tp + fn)) * 100.0, 2)
    accuracy = round(((tp + tn) / max(1, total_answered)) * 100.0, 2)
    coverage = round((total_answered / max(1, total_samples)) * 100.0, 2)
    avg_ms = round(sum(latencies_ms) / max(1, len(latencies_ms)), 2)

    return {
        "samples": total_samples,
        "answered": total_answered,
        "unknown": unknown,
        "coverage_pct": coverage,
        "accuracy_pct": accuracy,
        "precision_pct": precision,
        "recall_pct": recall,
        "avg_latency_ms": avg_ms,
    }


def train_and_benchmark(epochs: int = 12, imgsz: int = 128, batch: int = 32) -> None:
    """Fine-tune YOLOv8n-cls on CPU and record before/after metrics into SQLite."""
    if not (CLS_DATASET_DIR / "train").exists():
        raise FileNotFoundError("Dataset missing. Run scripts/prepare_helmet_dataset.py first.")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    yolo_cfg = MODELS_DIR / ".ultralytics"
    yolo_cfg.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("YOLO_CONFIG_DIR", str(yolo_cfg))

    base_weights = MODELS_DIR / "yolov8n-cls.pt"
    model = YOLO(str(base_weights) if base_weights.exists() else "yolov8n-cls.pt")

    run_dir = ROOT_DIR / "runs" / "helmet_cls"
    model.train(
        data=str(CLS_DATASET_DIR),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        device="cpu",
        workers=0,
        project=str(run_dir.parent),
        name=run_dir.name,
        exist_ok=True,
        hsv_v=0.45,
        hsv_s=0.5,
        fliplr=0.5,
        erasing=0.1,
    )

    best_pt = run_dir / "weights" / "best.pt"
    if not best_pt.exists():
        raise RuntimeError(f"Expected trained weights missing at {best_pt}")
    shutil.copy2(best_pt, CUSTOM_HELMET_MODEL_PATH)
    print(f"Saved fine-tuned weights -> {CUSTOM_HELMET_MODEL_PATH}")

    trained_model = YOLO(str(CUSTOM_HELMET_MODEL_PATH))

    db = DatabaseManager(DB_PATH)
    db.init_db(reset=False)
    with db.connect() as conn:
        conn.execute("DELETE FROM benchmark_runs WHERE dataset_label LIKE 'Helmet Eval%';")

    splits = [
        ("Daylight Held-Out Test", CLS_DATASET_DIR / "test"),
        ("Low-Light / Dusk-Blur Test", CLS_DATASET_DIR / "test_lowlight"),
    ]
    for label, sp_dir in splits:
        heur = _eval_split(sp_dir, model=None)
        ft = _eval_split(sp_dir, model=trained_model, conf_gate=0.65)
        print(f"\n[{label}]")
        print("  Heuristic Baseline :", heur)
        print("  Fine-Tuned YOLOv8n :", ft)

        db.record_benchmark(
            dataset_label=f"Helmet Eval ({label}) - Heuristic Baseline",
            condition=f"Samples={heur['samples']}, Answered={heur['answered']} ({heur['coverage_pct']}% cov)",
            source_type="Measured-CV",
            frames_tested=int(heur["samples"]),
            detections_count=int(heur["answered"]),
            avg_latency_ms=heur["avg_latency_ms"],
            precision_pct=heur["precision_pct"],
            recall_pct=heur["recall_pct"],
            known_failure_mode=(
                "Rule-based HSV/Laplacian baseline confuses dark helmets with hair; "
                f"abstains on {heur['unknown']} dark/ambiguous crops."
            ),
        )
        db.record_benchmark(
            dataset_label=f"Helmet Eval ({label}) - Fine-Tuned YOLOv8n-cls",
            condition=(
                f"Samples={ft['samples']}, Answered={ft['answered']} ({ft['coverage_pct']}% cov), "
                f"Acc={ft['accuracy_pct']}%"
            ),
            source_type="Measured-CV",
            frames_tested=int(ft["samples"]),
            detections_count=int(ft["answered"]),
            avg_latency_ms=ft["avg_latency_ms"],
            precision_pct=ft["precision_pct"],
            recall_pct=ft["recall_pct"],
            known_failure_mode=(
                f"Confidence gate (<0.65) abstained as Unknown on {ft['unknown']} ambiguous/dark crops; "
                "trained on CC-BY-4.0 biker dataset with synthetic dusk/blur augmentation."
            ),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune YOLOv8n-cls helmet classifier.")
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--imgsz", type=int, default=128)
    parser.add_argument("--batch", type=int, default=32)
    args = parser.parse_args()
    train_and_benchmark(epochs=args.epochs, imgsz=args.imgsz, batch=args.batch)


if __name__ == "__main__":
    main()
