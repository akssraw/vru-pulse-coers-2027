"""Download CC-BY-4.0 bike-helmet dataset from Hugging Face and build Day + Low-Light training crops."""

from __future__ import annotations

import json
import os
import random
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import cv2
import numpy as np
from huggingface_hub import snapshot_download

from vru_pulse.config import DATA_DIR

RAW_HF_DIR = DATA_DIR / "training" / "bike_helmet_hf"
CLS_DATASET_DIR = DATA_DIR / "training" / "helmet_cls_dataset"

# Category mapping from shravya11/bike-helmet-dataset COCO JSON
CAT_MAP = {
    "With Helmet": "helmet",
    "Without Helmet": "no_helmet",
}


def _apply_dusk_blur_aug(crop_bgr: np.ndarray, rng: random.Random) -> np.ndarray:
    """Create a realistic dusk/glare/motion-blur training variant for Indian road robustness."""
    gamma_scale = rng.uniform(0.38, 0.65)
    dark = np.clip(crop_bgr.astype(np.float32) * gamma_scale, 0, 255).astype(np.uint8)
    k = rng.choice([3, 5])
    return cv2.GaussianBlur(dark, (k, k), rng.uniform(0.6, 1.4))


def download_and_prepare(seed: int = 42) -> dict[str, dict[str, int]]:
    """Download CC-BY-4.0 splits and export cropped helmet/no_helmet folders for YOLOv8-cls."""
    RAW_HF_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id="shravya11/bike-helmet-dataset",
        repo_type="dataset",
        local_dir=str(RAW_HF_DIR),
        allow_patterns=["train/*", "valid/*", "test/*", "README*.txt", "README.md"],
    )

    rng = random.Random(seed)
    counts: dict[str, dict[str, int]] = {}
    split_map = {"train": "train", "valid": "val", "test": "test"}

    for hf_split, yolo_split in split_map.items():
        ann_path = RAW_HF_DIR / hf_split / "_annotations.coco.json"
        data = json.loads(ann_path.read_text(encoding="utf-8"))
        id_to_label = {
            c["id"]: CAT_MAP[c["name"]]
            for c in data.get("categories", [])
            if c["name"] in CAT_MAP
        }
        id_to_file = {im["id"]: im["file_name"] for im in data.get("images", [])}

        for cls_name in ("helmet", "no_helmet"):
            (CLS_DATASET_DIR / yolo_split / cls_name).mkdir(parents=True, exist_ok=True)
            if yolo_split == "test":
                (CLS_DATASET_DIR / "test_lowlight" / cls_name).mkdir(parents=True, exist_ok=True)

        counts[yolo_split] = {"helmet": 0, "no_helmet": 0}
        if yolo_split == "test":
            counts["test_lowlight"] = {"helmet": 0, "no_helmet": 0}

        img_cache: dict[str, np.ndarray] = {}
        for idx, ann in enumerate(data.get("annotations", [])):
            label = id_to_label.get(ann.get("category_id"))
            fname = id_to_file.get(ann.get("image_id"))
            if not label or not fname:
                continue

            if fname not in img_cache:
                img_path = RAW_HF_DIR / hf_split / fname
                loaded = cv2.imread(str(img_path))
                if loaded is None:
                    continue
                if len(img_cache) > 64:
                    img_cache.clear()
                img_cache[fname] = loaded
            img = img_cache[fname]
            h_img, w_img = img.shape[:2]

            x, y, bw, bh = [float(v) for v in ann["bbox"]]
            if bw < 16 or bh < 16:
                continue

            pad_x = 0.10 * bw
            pad_y = 0.10 * bh
            x1 = max(0, int(x - pad_x))
            y1 = max(0, int(y - pad_y))
            x2 = min(w_img, int(x + bw + pad_x))
            y2 = min(h_img, int(y + bh + pad_y))
            crop = img[y1:y2, x1:x2]
            if crop.size == 0 or crop.shape[0] < 16 or crop.shape[1] < 16:
                continue

            out_file = CLS_DATASET_DIR / yolo_split / label / f"{hf_split}_{idx}_{label}.jpg"
            cv2.imwrite(str(out_file), crop)
            counts[yolo_split][label] += 1

            # Add dusk/blur variant to training set and dedicated low-light test split
            if yolo_split == "train" and rng.random() < 0.45:
                aug_file = CLS_DATASET_DIR / "train" / label / f"{hf_split}_{idx}_{label}_dusk.jpg"
                cv2.imwrite(str(aug_file), _apply_dusk_blur_aug(crop, rng))
                counts["train"][label] += 1
            elif yolo_split == "test":
                ll_file = CLS_DATASET_DIR / "test_lowlight" / label / f"ll_{idx}_{label}.jpg"
                cv2.imwrite(str(ll_file), _apply_dusk_blur_aug(crop, rng))
                counts["test_lowlight"][label] += 1

    return counts


if __name__ == "__main__":
    summary = download_and_prepare()
    print("Prepared classification dataset at:", CLS_DATASET_DIR)
    for split_name, cls_counts in summary.items():
        print(f"  {split_name}: {cls_counts}")
