"""Configuration for Sentinel-VRU Edge Vision & Safety Backend."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
SAMPLE_DATA_DIR = PROJECT_ROOT / "sample_data"
SAMPLE_VIDEOS_DIR = SAMPLE_DATA_DIR / "videos"
DATA_DIR = BASE_DIR / "app" / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
MODEL_DIR = BASE_DIR / "models"
DB_PATH = DATA_DIR / "sentinel_vru.db"

for _d in (SAMPLE_DATA_DIR, SAMPLE_VIDEOS_DIR, DATA_DIR, UPLOAD_DIR, MODEL_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Inference constraints
MAX_VRAM_MB = int(os.getenv("SENTINEL_MAX_VRAM_MB", "3072"))  # Strictly < 3 GB VRAM
ONNX_MODEL_PATH = Path(os.getenv("SENTINEL_ONNX_MODEL", str(MODEL_DIR / "yolov8n.onnx")))
PT_MODEL_PATH = Path(os.getenv("SENTINEL_PT_MODEL", str(MODEL_DIR / "yolov8n.pt")))
CONF_THRESHOLD = float(os.getenv("SENTINEL_CONF_THRESHOLD", "0.35"))
TARGET_IMG_SIZE = int(os.getenv("SENTINEL_IMG_SIZE", "640"))

# Risk & alert thresholds
RISK_WARN_THRESHOLD = 45
RISK_CRITICAL_THRESHOLD = 72
ALERT_COOLDOWN_SEC = 4.0
LOG_SEVERITY_MIN = 55  # Log hazards >= 55 to crowd hazard map automatically

# CORS origins (dev & docker)
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "SENTINEL_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://localhost:3000,http://127.0.0.1:8000,http://localhost:8000",
    ).split(",")
    if o.strip()
]

# Hazard taxonomy (VRU-critical Indian road classes)
HAZARD_CLASSES = {
    "pothole": {
        "label": "Pothole / Surface Anomaly",
        "short": "Pothole",
        "base_severity": 62,
        "rider_weight": 1.25,
        "ped_weight": 0.65,
        "color": "#F59E0B",
        "recommended_action": "Brake smoothly and hold straight handlebar line",
    },
    "speed_breaker": {
        "label": "Unmarked Speed Breaker",
        "short": "Speed Breaker",
        "base_severity": 58,
        "rider_weight": 1.30,
        "ped_weight": 0.55,
        "color": "#F59E0B",
        "recommended_action": "Slow down to under 20 km/h before crest",
    },
    "pedestrian_blindspot": {
        "label": "Pedestrian in Blind Spot",
        "short": "Pedestrian",
        "base_severity": 80,
        "rider_weight": 1.35,
        "ped_weight": 0.70,
        "color": "#DC2626",
        "recommended_action": "Tap horn softly, cover brake, widen clearance",
    },
    "two_wheeler": {
        "label": "Two-Wheeler Close Proximity",
        "short": "Two-Wheeler",
        "base_severity": 52,
        "rider_weight": 1.05,
        "ped_weight": 1.15,
        "color": "#38BDF8",
        "recommended_action": "Maintain 1.5m lateral buffer",
    },
    "stray_obstacle": {
        "label": "Stray Animal / Road Obstacle",
        "short": "Stray / Obstacle",
        "base_severity": 74,
        "rider_weight": 1.30,
        "ped_weight": 0.85,
        "color": "#EA580C",
        "recommended_action": "Reduce speed immediately; erratic movement likely",
    },
    "lane_cutter": {
        "label": "Sudden Lane-Cutting Vehicle",
        "short": "Lane Cut",
        "base_severity": 86,
        "rider_weight": 1.40,
        "ped_weight": 1.50,
        "color": "#DC2626",
        "recommended_action": "Yield lane and brake; watch blind-spot escape",
    },
    "fast_vehicle": {
        "label": "Fast Approaching Vehicle",
        "short": "Fast Vehicle",
        "base_severity": 84,
        "rider_weight": 1.15,
        "ped_weight": 1.55,
        "color": "#DC2626",
        "recommended_action": "Hold curb — do not step into carriageway",
    },
}
