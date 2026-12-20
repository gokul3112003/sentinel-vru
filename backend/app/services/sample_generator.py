"""Generate 3 bundled synthetic Indian road demo clips (MP4) + GPS traces + seed hazards.

Runs automatically on first launch if sample assets are missing so Sentinel-VRU works
100% out-of-the-box without a webcam or external downloads.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

import cv2
import numpy as np

from app.config import SAMPLE_DATA_DIR, SAMPLE_VIDEOS_DIR

W, H = 640, 360
FPS = 12
DURATION_SEC = 10
TOTAL_FRAMES = FPS * DURATION_SEC

SAMPLE_VIDEOS_META = [
    {
        "id": "chennai_surface",
        "title": "Chennai Surface Hazards (Adyar → IITM)",
        "description": "Two-wheeler POV encountering deep monsoon potholes, an unmarked speed breaker, and an auto-rickshaw cutting across Sardar Patel Road.",
        "corridor": "Adyar — Sardar Patel Rd — IIT Madras",
        "mode_recommended": "two_wheeler",
        "duration_sec": DURATION_SEC,
        "fps": FPS,
        "frames": TOTAL_FRAMES,
        "filename": "chennai_pothole_speedbreaker.mp4",
        "hazards_featured": ["pothole", "speed_breaker", "lane_cutter", "two_wheeler"],
    },
    {
        "id": "guindy_blindspot",
        "title": "Urban Blind-Spot & Stray Obstacle (Guindy)",
        "description": "Busy market stretch featuring pedestrians stepping from left/right blind spots, stray cattle obstacle near curb, and close two-wheeler overtake.",
        "corridor": "Guindy Industrial Estate — Mount Rd",
        "mode_recommended": "two_wheeler",
        "duration_sec": DURATION_SEC,
        "fps": FPS,
        "frames": TOTAL_FRAMES,
        "filename": "blindspot_pedestrian_stray.mp4",
        "hazards_featured": ["pedestrian_blindspot", "stray_obstacle", "two_wheeler"],
    },
    {
        "id": "omr_safewalk",
        "title": "Pedestrian Safe-Walk Dusk Crossing (OMR)",
        "description": "Evening pedestrian crossing POV with fast-approaching vehicles, sudden lane-cutting taxi, and weaving commuter scooter on Rajiv Gandhi Salai.",
        "corridor": "OMR — Thiruvanmiyur to Taramani",
        "mode_recommended": "pedestrian",
        "duration_sec": DURATION_SEC,
        "fps": FPS,
        "frames": TOTAL_FRAMES,
        "filename": "pedestrian_safewalk_crossing.mp4",
        "hazards_featured": ["fast_vehicle", "lane_cutter", "two_wheeler", "speed_breaker"],
    },
]


def _draw_road_scene(frame: np.ndarray, t: float, dusk: bool = False, sign_text: str = "IITM 1.2 km") -> None:
    """Render perspective Indian urban arterial road with horizon, trees, buildings, and lane marks."""
    sky_top = (62, 54, 48) if dusk else (196, 178, 152)
    sky_bot = (88, 96, 118) if dusk else (228, 220, 206)
    horizon_y = int(H * 0.40)

    # Sky gradient (subtle atmospheric realism)
    for y in range(horizon_y):
        a = y / max(1, horizon_y)
        col = tuple(int(sky_top[c] * (1 - a) + sky_bot[c] * a) for c in range(3))
        frame[y, :] = col

    # Distant city skyline blocks
    rng_blocks = [(0, 62, 52), (66, 118, 42), (125, 190, 58), (455, 520, 48), (528, 595, 62), (600, 640, 44)]
    b_col = (52, 56, 60) if dusk else (142, 138, 130)
    for x1, x2, bh in rng_blocks:
        cv2.rectangle(frame, (x1, horizon_y - bh), (x2, horizon_y), b_col, -1)

    # Roadside shoulders / footpaths
    foot_col = (68, 72, 74) if dusk else (132, 128, 120)
    frame[horizon_y:, :] = foot_col

    # Main asphalt carriageway (perspective trapezoid)
    road_pts = np.array([[205, horizon_y], [435, horizon_y], [625, H], [15, H]], dtype=np.int32)
    asphalt = (68, 70, 72) if dusk else (106, 108, 110)
    cv2.fillPoly(frame, [road_pts], asphalt)

    # Shoulder curbs
    curb_col = (140, 145, 148) if dusk else (196, 194, 188)
    cv2.line(frame, (205, horizon_y), (15, H), curb_col, 4, cv2.LINE_AA)
    cv2.line(frame, (435, horizon_y), (625, H), curb_col, 4, cv2.LINE_AA)

    # Scrolling dashed lane divider
    for k in range(7):
        phase = ((k / 7.0) + t * 0.45) % 1.0
        p1 = phase ** 1.7
        p2 = min(1.0, (phase + 0.075) ** 1.7)
        y1 = int(horizon_y + (H - horizon_y) * p1)
        y2 = int(horizon_y + (H - horizon_y) * p2)
        if y2 > y1 + 2:
            thick = max(1, int(1 + 5 * p1))
            cv2.line(frame, (W // 2, y1), (W // 2, y2), (218, 218, 210), thick)

    # Scrolling roadside green sign board on left/right
    sp = (t * 0.30) % 1.0
    if 0.08 < sp < 0.72:
        sx = int(435 + 145 * sp)
        sy = int(horizon_y - 36 - 24 * sp)
        sw = int(52 + 34 * sp)
        sh = int(20 + 12 * sp)
        cv2.line(frame, (sx + sw // 2, sy + sh), (sx + sw // 2, int(horizon_y + 105 * sp)), (90, 92, 95), 3)
        cv2.rectangle(frame, (sx, sy), (sx + sw, sy + sh), (54, 122, 46), -1)
        cv2.rectangle(frame, (sx, sy), (sx + sw, sy + sh), (235, 240, 235), 1)
        cv2.putText(frame, sign_text, (sx + 4, sy + sh - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.30 + 0.10 * sp, (255, 255, 255), 1)


def _draw_pothole(frame: np.ndarray, cx: int, cy: int, rx: int, ry: int) -> None:
    # Dark jagged asphalt depression with brighter cracked rim so CV detects crisp cavity
    cv2.ellipse(frame, (cx, cy), (rx + 4, ry + 3), 0, 0, 360, (148, 148, 145), 2)
    cv2.ellipse(frame, (cx, cy), (rx, ry), 0, 0, 360, (24, 24, 26), -1)
    cv2.ellipse(frame, (cx - rx // 5, cy - ry // 5), (max(3, rx // 2), max(2, ry // 2)), 0, 0, 360, (14, 14, 16), -1)


def _draw_speed_breaker(frame: np.ndarray, cy: int, half_w: int, h: int) -> None:
    x1, x2 = max(35, W // 2 - half_w), min(W - 35, W // 2 + half_w)
    cv2.rectangle(frame, (x1, cy - h // 2), (x2, cy + h // 2), (176, 174, 168), -1)
    # Faded amber-white warning chevrons
    step = max(18, (x2 - x1) // 7)
    for x in range(x1 + 4, x2 - 12, step):
        cv2.rectangle(frame, (x, cy - h // 2 + 1), (min(x2, x + step // 2), cy + h // 2 - 1), (42, 185, 232), -1)


def _draw_auto_rickshaw(frame: np.ndarray, cx: int, bottom_y: int, scale: float) -> None:
    """Draw iconic Indian yellow-green auto-rickshaw (strong yellow body cue)."""
    bw = int(68 * scale)
    bh = int(64 * scale)
    x1, y1 = cx - bw // 2, bottom_y - bh
    # Green lower chassis + yellow canopy
    cv2.rectangle(frame, (x1, y1 + int(bh * 0.48)), (x1 + bw, bottom_y - 6), (32, 128, 42), -1)
    cv2.rectangle(frame, (x1, y1), (x1 + bw, y1 + int(bh * 0.56)), (28, 198, 245), -1)
    # Windshield
    cv2.rectangle(frame, (x1 + int(bw * 0.14), y1 + int(bh * 0.14)), (x1 + int(bw * 0.86), y1 + int(bh * 0.42)), (55, 62, 70), -1)
    # Wheels
    wr = max(4, int(9 * scale))
    cv2.circle(frame, (x1 + int(bw * 0.2), bottom_y - wr // 2), wr, (22, 22, 24), -1)
    cv2.circle(frame, (x1 + int(bw * 0.8), bottom_y - wr // 2), wr, (22, 22, 24), -1)


def _draw_car(frame: np.ndarray, cx: int, bottom_y: int, scale: float) -> None:
    """Draw crimson/red sedan rear/front view (strong red chassis cue)."""
    bw = int(96 * scale)
    bh = int(58 * scale)
    x1, y1 = cx - bw // 2, bottom_y - bh
    cv2.rectangle(frame, (x1, y1 + int(bh * 0.35)), (x1 + bw, bottom_y - 6), (34, 42, 206), -1)
    cv2.rectangle(frame, (x1 + int(bw * 0.12), y1), (x1 + int(bw * 0.88), y1 + int(bh * 0.42)), (28, 36, 185), -1)
    cv2.rectangle(frame, (x1 + int(bw * 0.18), y1 + int(bh * 0.10)), (x1 + int(bw * 0.82), y1 + int(bh * 0.36)), (45, 52, 62), -1)
    # Headlights
    hl = max(3, int(9 * scale))
    cv2.rectangle(frame, (x1 + 6, y1 + int(bh * 0.56)), (x1 + 6 + hl * 2, y1 + int(bh * 0.72)), (215, 248, 255), -1)
    cv2.rectangle(frame, (x1 + bw - 6 - hl * 2, y1 + int(bh * 0.56)), (x1 + bw - 6, y1 + int(bh * 0.72)), (215, 248, 255), -1)
    wr = max(4, int(10 * scale))
    cv2.circle(frame, (x1 + int(bw * 0.2), bottom_y - wr // 2), wr, (20, 20, 22), -1)
    cv2.circle(frame, (x1 + int(bw * 0.8), bottom_y - wr // 2), wr, (20, 20, 22), -1)


def _draw_two_wheeler(frame: np.ndarray, cx: int, bottom_y: int, scale: float) -> None:
    """Draw rider on two-wheeler (blue/cobalt commuter bike jacket)."""
    bw = int(34 * scale)
    bh = int(68 * scale)
    # Tires
    cv2.ellipse(frame, (cx, bottom_y - int(11 * scale)), (max(4, int(7 * scale)), max(7, int(14 * scale))), 0, 0, 360, (25, 25, 28), -1)
    # Bike frame & rider torso (blue)
    cv2.rectangle(frame, (cx - bw // 2, bottom_y - int(bh * 0.78)), (cx + bw // 2, bottom_y - int(18 * scale)), (204, 118, 28), -1)
    # Helmet
    cv2.circle(frame, (cx, bottom_y - int(bh * 0.88)), max(6, int(12 * scale)), (222, 138, 42), -1)


def _draw_pedestrian(frame: np.ndarray, cx: int, bottom_y: int, scale: float) -> None:
    """Draw crossing pedestrian silhouette (magenta/coral shirt for clear demo visibility)."""
    pw = int(26 * scale)
    ph = int(76 * scale)
    cv2.rectangle(frame, (cx - pw // 2, bottom_y - int(ph * 0.72)), (cx + pw // 2, bottom_y - int(ph * 0.28)), (168, 52, 186), -1)
    cv2.rectangle(frame, (cx - int(pw * 0.36), bottom_y - int(ph * 0.30)), (cx - 2, bottom_y), (145, 42, 155), -1)
    cv2.rectangle(frame, (cx + 2, bottom_y - int(ph * 0.30)), (cx + int(pw * 0.36), bottom_y), (145, 42, 155), -1)
    cv2.circle(frame, (cx, bottom_y - int(ph * 0.86)), max(5, int(11 * scale)), (135, 76, 175), -1)


def _draw_stray_cattle(frame: np.ndarray, cx: int, bottom_y: int, scale: float) -> None:
    """Draw stray brown/ochre cow/dog obstacle standing across roadside edge."""
    bw = int(76 * scale)
    bh = int(42 * scale)
    cv2.ellipse(frame, (cx, bottom_y - int(bh * 0.62)), (bw // 2, int(bh * 0.38)), 0, 0, 360, (42, 92, 156), -1)
    # Head
    cv2.circle(frame, (cx - bw // 2 + 4, bottom_y - int(bh * 0.76)), max(6, int(12 * scale)), (36, 82, 142), -1)
    # Legs
    for ox in (-0.34, -0.14, 0.16, 0.34):
        lx = int(cx + bw * ox)
        cv2.rectangle(frame, (lx - 4, bottom_y - int(bh * 0.45)), (lx + 4, bottom_y), (32, 74, 130), -1)


def _encode_video(path: Path, frames: List[np.ndarray]) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, FPS, (W, H))
    for fr in frames:
        writer.write(fr)
    writer.release()


def _build_chennai_surface() -> List[np.ndarray]:
    frames = []
    for i in range(TOTAL_FRAMES):
        t = i / FPS
        frame = np.zeros((H, W, 3), dtype=np.uint8)
        _draw_road_scene(frame, t, dusk=False, sign_text="ADYAR / IITM")

        # Event 1 (0..4.5s): Pothole growing inside ego lane
        if t < 5.0:
            p = ((t) % 5.0) / 5.0
            py = int(198 + 132 * (p ** 1.35))
            px = int(312 - 38 * p)
            rx = int(14 + 34 * p)
            ry = int(6 + 15 * p)
            _draw_pothole(frame, px, py, rx, ry)

        # Event 2 (2.2..7.2s): Unmarked speed breaker spanning lane
        if 2.2 <= t <= 7.4:
            p = (t - 2.2) / 5.2
            sy = int(196 + 132 * (p ** 1.3))
            _draw_speed_breaker(frame, sy, int(92 + 122 * p), int(8 + 12 * p))

        # Event 3 (3.5..9.5s): Auto-rickshaw cutting from right into ego lane
        if 3.5 <= t <= 9.8:
            p = (t - 3.5) / 6.3
            ax = int(510 - 210 * p)
            ay = int(218 + 94 * (p ** 1.2))
            _draw_auto_rickshaw(frame, ax, ay, 0.65 + 0.65 * p)

        # Event 4 (0.8..6.0s): Commuter two-wheeler ahead on left edge
        if 0.6 <= t <= 6.2:
            p = (t - 0.6) / 5.6
            bx = int(250 - 30 * math.sin(p * 3.0))
            by = int(224 + 68 * p)
            _draw_two_wheeler(frame, bx, by, 0.62 + 0.42 * p)

        # Slight realistic handlebar micro-shake
        dx = int(1.5 * math.sin(i * 1.3))
        dy = int(1.5 * math.cos(i * 1.7))
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        frame = cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        frames.append(frame)
    return frames


def _build_guindy_blindspot() -> List[np.ndarray]:
    frames = []
    for i in range(TOTAL_FRAMES):
        t = i / FPS
        frame = np.zeros((H, W, 3), dtype=np.uint8)
        _draw_road_scene(frame, t, dusk=False, sign_text="GUINDY 0.8km")

        # Event 1 (0.5..5.8s): Pedestrian darting from left blind spot
        if 0.4 <= t <= 6.2:
            p = (t - 0.4) / 5.8
            px = int(95 + 215 * p)
            py = int(246 + 76 * p)
            _draw_pedestrian(frame, px, py, 0.72 + 0.50 * p)

        # Event 2 (2.5..9.8s): Stray cattle standing in right-center lane
        if 2.0 <= t <= 9.8:
            p = (t - 2.0) / 7.8
            cx = int(420 - 65 * p)
            cy = int(214 + 106 * (p ** 1.15))
            _draw_stray_cattle(frame, cx, cy, 0.62 + 0.68 * p)

        # Event 3 (5.0..9.8s): Second pedestrian from right blind spot
        if 5.0 <= t <= 9.8:
            p = (t - 5.0) / 4.8
            px = int(545 - 165 * p)
            py = int(248 + 70 * p)
            _draw_pedestrian(frame, px, py, 0.76 + 0.45 * p)

        # Event 4 (0..5.2s): Close two-wheeler overtake
        if t < 5.5:
            p = t / 5.5
            bx = int(465 - 80 * p)
            by = int(232 + 95 * p)
            _draw_two_wheeler(frame, bx, by, 0.65 + 0.65 * p)

        frames.append(frame)
    return frames


def _build_omr_safewalk() -> List[np.ndarray]:
    frames = []
    for i in range(TOTAL_FRAMES):
        t = i / FPS
        frame = np.zeros((H, W, 3), dtype=np.uint8)
        _draw_road_scene(frame, t, dusk=True, sign_text="OMR / IT CORR")

        # Event 1 (0.4..6.0s): Fast approaching red car closing rapidly
        if 0.3 <= t <= 6.2:
            p = (t - 0.3) / 5.9
            cx = int(385 - 55 * p)
            cy = int(206 + 132 * (p ** 1.45))
            _draw_car(frame, cx, cy, 0.55 + 0.95 * p)

        # Event 2 (3.0..9.5s): Sudden lane-cutting auto from left
        if 3.0 <= t <= 9.6:
            p = (t - 3.0) / 6.6
            ax = int(145 + 215 * p)
            ay = int(218 + 105 * (p ** 1.25))
            _draw_auto_rickshaw(frame, ax, ay, 0.62 + 0.78 * p)

        # Event 3 (1.2..7.8s): Two-wheeler weaving close
        if 1.0 <= t <= 8.0:
            p = (t - 1.0) / 7.0
            bx = int(205 + 140 * math.sin(p * 3.14))
            by = int(222 + 96 * p)
            _draw_two_wheeler(frame, bx, by, 0.62 + 0.58 * p)

        # Event 4 (4.8..9.8s): Unmarked speed breaker
        if 4.8 <= t <= 9.8:
            p = (t - 4.8) / 5.0
            sy = int(202 + 124 * (p ** 1.3))
            _draw_speed_breaker(frame, sy, int(92 + 115 * p), int(8 + 10 * p))

        frames.append(frame)
    return frames


def generate_gps_traces() -> None:
    """Create realistic Indian urban GPS corridor traces in sample_data/."""
    # Chennai: Adyar Signal → Sardar Patel Rd → Guindy → IIT Madras Main Gate → Taramani
    chennai_coords = [
        (13.0067, 80.2565, "Adyar Signal — Lattice Bridge Rd", 26),
        (13.0061, 80.2498, "Sardar Patel Rd — Gandhi Nagar", 31),
        (13.0055, 80.2422, "IIT Madras Main Gate Approach", 29),
        (13.0046, 80.2361, "Sardar Patel Rd — CLRI Bus Stop", 24),
        (13.0033, 80.2289, "Guindy Park — Cancer Institute Stretch", 34),
        (13.0019, 80.2215, "Guindy Kathipara Approach", 22),
        (12.9990, 80.2188, "Guindy Industrial Estate", 27),
        (12.9942, 80.2256, "Velachery Bypass — Little Mount", 32),
        (12.9898, 80.2364, "Taramani Link Rd — IITM Research Park", 30),
        (12.9862, 80.2448, "OMR — Thiruvanmiyur Junction", 25),
    ]
    chennai_trace = []
    base = datetime.now(timezone.utc) - timedelta(minutes=25)
    for idx in range(len(chennai_coords) - 1):
        lat1, lng1, cor, spd1 = chennai_coords[idx]
        lat2, lng2, _, spd2 = chennai_coords[idx + 1]
        for step in range(4):
            f = step / 4.0
            chennai_trace.append(
                {
                    "lat": round(lat1 + (lat2 - lat1) * f, 6),
                    "lng": round(lng1 + (lng2 - lng1) * f, 6),
                    "speed_kmh": round(spd1 + (spd2 - spd1) * f, 1),
                    "corridor": cor,
                    "timestamp": (base + timedelta(seconds=(idx * 4 + step) * 8)).isoformat(),
                }
            )
    (SAMPLE_DATA_DIR / "chennai_gps_trace.json").write_text(
        json.dumps(chennai_trace, indent=2), encoding="utf-8"
    )

    # Bengaluru: Koramangala → HSR Layout → Silk Board corridor
    blr_coords = [
        (12.9352, 77.6245, "Koramangala 80ft Rd", 24),
        (12.9279, 77.6271, "Sony World Junction", 21),
        (12.9175, 77.6238, "Silk Board Flyover Service Rd", 19),
        (12.9121, 77.6446, "HSR Layout 27th Main", 28),
        (12.9081, 77.6512, "Agara Lake Safe-Walk Stretch", 31),
    ]
    blr_trace = []
    for idx in range(len(blr_coords) - 1):
        lat1, lng1, cor, spd1 = blr_coords[idx]
        lat2, lng2, _, spd2 = blr_coords[idx + 1]
        for step in range(5):
            f = step / 5.0
            blr_trace.append(
                {
                    "lat": round(lat1 + (lat2 - lat1) * f, 6),
                    "lng": round(lng1 + (lng2 - lng1) * f, 6),
                    "speed_kmh": round(spd1 + (spd2 - spd1) * f, 1),
                    "corridor": cor,
                    "timestamp": (base + timedelta(seconds=(idx * 5 + step) * 9)).isoformat(),
                }
            )
    (SAMPLE_DATA_DIR / "bengaluru_gps_trace.json").write_text(
        json.dumps(blr_trace, indent=2), encoding="utf-8"
    )


def generate_seed_hazards() -> None:
    """Create rich pre-seeded Chennai/IITM blackspot hazard dataset."""
    now = datetime.now(timezone.utc)
    raw = [
        ("pothole", "Pothole / Surface Anomaly", "high", 68, 9.5, 1.4, 13.0058, 80.2442, "Adyar — Sardar Patel Rd — IIT Madras", "two_wheeler", 0.91, "Brake smoothly and hold straight handlebar line"),
        ("pothole", "Pothole / Surface Anomaly", "critical", 81, 6.2, 0.9, 13.0063, 80.2512, "Adyar — Sardar Patel Rd — IIT Madras", "two_wheeler", 0.93, "Severe edge crater; avoid left shoulder dip"),
        ("speed_breaker", "Unmarked Speed Breaker", "high", 64, 12.0, 1.7, 13.0051, 80.2395, "Adyar — Sardar Patel Rd — IIT Madras", "two_wheeler", 0.88, "Slow down to under 20 km/h before crest"),
        ("pedestrian_blindspot", "Pedestrian in Blind Spot", "critical", 87, 7.0, 1.0, 13.0055, 80.2422, "IIT Madras Main Gate Crossing", "two_wheeler", 0.92, "Tap horn softly, cover brake, widen clearance"),
        ("lane_cutter", "Sudden Lane-Cutting Vehicle", "critical", 89, 8.4, 1.1, 13.0038, 80.2314, "Sardar Patel Rd — CLRI Stretch", "two_wheeler", 0.90, "Yield lane and brake; watch blind-spot escape"),
        ("stray_obstacle", "Stray Animal / Road Obstacle", "high", 74, 11.2, 1.6, 13.0029, 80.2268, "Guindy Industrial Estate — Mount Rd", "two_wheeler", 0.86, "Reduce speed immediately; erratic movement likely"),
        ("two_wheeler", "Two-Wheeler Close Proximity", "moderate", 51, 9.8, 1.8, 13.0042, 80.2348, "Sardar Patel Rd — CLRI Stretch", "two_wheeler", 0.84, "Maintain 1.5m lateral buffer"),
        ("fast_vehicle", "Fast Approaching Vehicle", "critical", 91, 14.5, 1.1, 12.9866, 80.2442, "OMR — Thiruvanmiyur to Taramani", "pedestrian", 0.94, "Hold curb — do not step into carriageway"),
        ("pedestrian_blindspot", "Pedestrian in Blind Spot", "high", 77, 8.8, 1.3, 12.9904, 80.2356, "Taramani Link Rd — IITM Research Park", "two_wheeler", 0.89, "Slow near bus bay egress"),
        ("pothole", "Pothole / Surface Anomaly", "high", 66, 11.0, 1.5, 12.9998, 80.2202, "Guindy Industrial Estate — Mount Rd", "two_wheeler", 0.87, "Water-logged patch after rain; avoid center track"),
        ("speed_breaker", "Unmarked Speed Breaker", "moderate", 54, 15.2, 2.2, 12.9949, 80.2262, "Velachery Bypass — Little Mount", "two_wheeler", 0.85, "Unpainted hump ahead near school zone"),
        ("lane_cutter", "Sudden Lane-Cutting Vehicle", "critical", 85, 9.1, 1.2, 13.0069, 80.2561, "Adyar Signal — Lattice Bridge Rd", "pedestrian", 0.89, "Auto cutting across left-turn slip road"),
        ("stray_obstacle", "Stray Animal / Road Obstacle", "high", 72, 13.4, 1.9, 12.9891, 80.2389, "OMR — Thiruvanmiyur to Taramani", "two_wheeler", 0.83, "Parked debris obstructing cycle/2W lane"),
        ("fast_vehicle", "Fast Approaching Vehicle", "high", 79, 16.0, 1.5, 13.0017, 80.2219, "Guindy Kathipara Approach", "pedestrian", 0.88, "Wait for gap before crossing service lane"),
        ("two_wheeler", "Two-Wheeler Close Proximity", "moderate", 48, 10.6, 2.0, 12.9922, 80.2308, "Velachery Bypass — Little Mount", "pedestrian", 0.82, "Wrong-side scooter alert on footpath edge"),
        ("pothole", "Pothole / Surface Anomaly", "low", 34, 21.0, 3.1, 12.9879, 80.2418, "Taramani Link Rd — IITM Research Park", "two_wheeler", 0.79, "Minor surface raveling; safe passage possible"),
        ("pothole", "Pothole / Surface Anomaly", "high", 71, 8.2, 1.2, 13.0052, 80.2411, "IIT Madras Main Gate Crossing", "two_wheeler", 0.90, "Recurring pothole cluster at drainage grate"),
        ("lane_cutter", "Sudden Lane-Cutting Vehicle", "high", 78, 10.8, 1.4, 12.9968, 80.2230, "Guindy Industrial Estate — Mount Rd", "two_wheeler", 0.87, "Commercial van merging sharply without signal"),
    ]
    hazards = []
    for idx, r in enumerate(raw):
        hazards.append(
            {
                "id": f"seed-{idx+1:03d}",
                "hazard_type": r[0],
                "label": r[1],
                "severity": r[2],
                "risk_score": r[3],
                "distance_m": r[4],
                "ttc_sec": r[5],
                "lat": r[6],
                "lng": r[7],
                "corridor": r[8],
                "mode": r[9],
                "source": "crowd_seed",
                "confidence": r[10],
                "recommended_action": r[11],
                "trip_id": "trip-seed-iitm" if idx < 10 else "trip-seed-omr",
                "timestamp": (now - timedelta(minutes=(idx * 17 + 12))).isoformat(),
                "synced": idx % 3 == 0,
            }
        )

    trips = [
        {
            "id": "trip-seed-iitm",
            "started_at": (now - timedelta(hours=3)).isoformat(),
            "ended_at": (now - timedelta(hours=2, minutes=38)).isoformat(),
            "mode": "two_wheeler",
            "corridor": "Adyar — Sardar Patel Rd — IIT Madras",
            "source_name": "Commute Ride — Helmet Cam",
            "frames_processed": 1440,
            "avg_risk": 34.2,
            "max_risk": 89,
            "safety_score": 78,
            "hazards_detected": 10,
            "hazards_avoided": 9,
            "critical_alerts": 3,
        },
        {
            "id": "trip-seed-omr",
            "started_at": (now - timedelta(hours=6)).isoformat(),
            "ended_at": (now - timedelta(hours=5, minutes=44)).isoformat(),
            "mode": "pedestrian",
            "corridor": "OMR — Thiruvanmiyur to Taramani",
            "source_name": "Evening Safe-Walk Log",
            "frames_processed": 960,
            "avg_risk": 41.5,
            "max_risk": 91,
            "safety_score": 71,
            "hazards_detected": 8,
            "hazards_avoided": 7,
            "critical_alerts": 2,
        },
    ]

    (SAMPLE_DATA_DIR / "seed_hazards.json").write_text(
        json.dumps({"hazards": hazards, "trips": trips}, indent=2), encoding="utf-8"
    )


def ensure_sample_assets() -> None:
    """Generate sample GPS traces, seed hazards, and 3 demo MP4 clips if not present."""
    if not (SAMPLE_DATA_DIR / "chennai_gps_trace.json").exists():
        generate_gps_traces()
    if not (SAMPLE_DATA_DIR / "seed_hazards.json").exists():
        generate_seed_hazards()

    builders = {
        "chennai_pothole_speedbreaker.mp4": _build_chennai_surface,
        "blindspot_pedestrian_stray.mp4": _build_guindy_blindspot,
        "pedestrian_safewalk_crossing.mp4": _build_omr_safewalk,
    }
    for fname, fn in builders.items():
        fpath = SAMPLE_VIDEOS_DIR / fname
        if not fpath.exists() or fpath.stat().st_size < 10_000:
            _encode_video(fpath, fn())
