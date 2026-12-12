"""Central configuration, thresholds, and Theme 02 intervention rules."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SQL_SCHEMA_PATH = ROOT_DIR / "sql" / "schema.sql"
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "vru_pulse.db"
VIDEOS_DIR = DATA_DIR / "videos"
OUTPUTS_DIR = DATA_DIR / "outputs"
MODELS_DIR = ROOT_DIR / "models"

DEFAULT_YOLO_MODEL = "yolov8n.pt"
CUSTOM_DETECTOR_MODEL_PATH = MODELS_DIR / "indian_vru_yolov8.pt"
CUSTOM_HELMET_MODEL_PATH = MODELS_DIR / "helmet_yolov8.pt"

# COCO class IDs used by yolov8n.pt
COCO_CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

MOTORIZED_FOUR_PLUS_WHEELER = {"car", "bus", "truck", "autorickshaw"}

# Detection & risk heuristics (pixel-normalized against frame diagonal)
DEFAULT_CONFIDENCE = 0.25
CLOSE_PASS_GAP_NORM = 0.085
CROSSING_CONFLICT_GAP_NORM = 0.11
TTC_ALERT_SEC = 2.0

# Visibility thresholds (0-255 luminance scale)
LOW_LUMINANCE_THRESHOLD = 65.0
DUSK_LUMINANCE_THRESHOLD = 105.0
GLARE_RATIO_THRESHOLD = 0.015
BLUR_LAPLACIAN_THRESHOLD = 45.0

# Theme 02 intervention catalog mapped to SQL risk triggers
INTERVENTION_CATALOG = {
    "night_visibility": {
        "target_pillar": "Visibility",
        "recommended_action": (
            "Install solar LED pedestrian crossing beacons, retro-reflective "
            "delineators, and high-contrast chevron markings at unlit approach."
        ),
        "deployer_agency": "State PWD / Municipal Streetlight Cell",
        "estimated_cost_inr": 35000,
        "expected_impact": "Improves night detection distance for drivers seeing 2W riders & pedestrians.",
    },
    "safe_crossing": {
        "target_pillar": "Safe Crossing",
        "recommended_action": (
            "Deploy raised tabletop pedestrian crossing with thermoplastic zebra "
            "paint and rumble strips 50m upstream to slow turning vehicles."
        ),
        "deployer_agency": "Municipal Engineering / NHAI Corridor Unit",
        "estimated_cost_inr": 65000,
        "expected_impact": "Reduces vehicle-pedestrian crossing conflict speed & close-pass severity.",
    },
    "two_wheeler_behavior": {
        "target_pillar": "Behavior Change",
        "recommended_action": (
            "Launch targeted 18-45 commuter & college-zone helmet/visibility nudge "
            "campaign with reflective sticker kits and peak-hour patrol presence."
        ),
        "deployer_agency": "District Traffic Police & Campus Road Safety Cell",
        "estimated_cost_inr": 15000,
        "expected_impact": "Targets 66.1% high-risk 18-45 age demographic on repeat commuter routes.",
    },
    "close_pass_enforcement": {
        "target_pillar": "Enforcement",
        "recommended_action": (
            "Repurpose existing junction CCTV feeds for automated close-pass / "
            "triple-riding alert logging during 6 PM - 10 PM peak risk window."
        ),
        "deployer_agency": "Smart City ICCC / Traffic Police",
        "estimated_cost_inr": 5000,
        "expected_impact": "Zero new roadside hardware; prioritizes patrol hours via SQL hotspots.",
    },
}
