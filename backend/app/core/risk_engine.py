"""Dynamic Risk Scoring (0-100), Proximity/TTC proxy, and Mode-Aware Alert Engine."""
from __future__ import annotations

from typing import List, Optional, Tuple

from app.config import HAZARD_CLASSES, RISK_CRITICAL_THRESHOLD, RISK_WARN_THRESHOLD
from app.core.tracker import TrackState
from app.models.schemas import BoundingBox, Detection, OperatingMode, SeverityLevel


def classify_zone(bbox: Tuple[float, float, float, float]) -> str:
    x1, y1, x2, y2 = bbox
    cx = (x1 + x2) * 0.5
    bottom = y2
    if bottom < 0.42:
        return "far_field"
    if cx < 0.30:
        return "left_blindspot"
    if cx > 0.70:
        return "right_blindspot"
    return "ego_lane"


def estimate_distance_m(bbox: Tuple[float, float, float, float], hazard_type: str) -> float:
    """Estimate forward distance in meters using ground-plane bottom-edge perspective proxy."""
    x1, y1, x2, y2 = bbox
    bottom = max(0.28, min(0.99, y2))
    box_h = max(0.02, y2 - y1)
    # Perspective ground mapping tuned for handlebar / dashcam FOV (~65 deg)
    ground_dist = (1.0 - bottom) * 34.0 + 2.2
    # Blend with bbox height cue for vertical objects
    if hazard_type in ("pothole", "speed_breaker"):
        dist = ground_dist * 0.92 + (1.0 / (box_h + 0.09)) * 0.45
    else:
        height_dist = 4.2 / (box_h + 0.07)
        dist = ground_dist * 0.65 + height_dist * 0.35
    return round(max(1.5, min(55.0, dist)), 1)


def estimate_ttc_sec(
    expansion_rate: float, distance_m: float, speed_kmh: float, hazard_type: str
) -> Optional[float]:
    """Compute TTC proxy from bounding-box expansion rate and ego-speed fallback."""
    # From optical expansion theory: TTC ≈ 2 / (dA/A / dt)
    if expansion_rate > 0.14:
        ttc_exp = 2.0 / expansion_rate
        if 0.35 <= ttc_exp <= 12.0:
            return round(ttc_exp, 2)

    # Static ground-hazard or steady closing proxy from ego speed
    speed_ms = max(2.0, speed_kmh / 3.6)
    if hazard_type in ("pothole", "speed_breaker", "stray_obstacle", "pedestrian_blindspot", "lane_cutter", "fast_vehicle"):
        return round(max(0.4, min(12.0, distance_m / speed_ms)), 2)
    return None


def severity_from_score(score: int) -> SeverityLevel:
    if score >= RISK_CRITICAL_THRESHOLD:
        return "critical"
    if score >= RISK_WARN_THRESHOLD + 10:
        return "high"
    if score >= 32:
        return "moderate"
    return "low"


def _side_word(cx: float) -> str:
    if cx < 0.34:
        return "left"
    if cx > 0.66:
        return "right"
    return "ahead"


def build_spoken_alert(
    hazard_type: str, distance_m: float, cx: float, mode: OperatingMode, severity: SeverityLevel
) -> Optional[str]:
    if severity in ("low",):
        return None
    d = int(round(distance_m))
    side = _side_word(cx)
    if mode == "pedestrian":
        if hazard_type in ("fast_vehicle", "lane_cutter"):
            return f"Stop! Fast vehicle approaching from {side}, {d} meters"
        if hazard_type == "two_wheeler":
            return f"Caution, bike approaching {side}, {d} meters"
        if hazard_type == "stray_obstacle":
            return f"Watch step, obstacle {side}"
        return f"Hazard {side}, {d} meters"
    else:
        if hazard_type == "pothole":
            return f"Pothole {side}, {d} meters"
        if hazard_type == "speed_breaker":
            return f"Unmarked speed breaker ahead, {d} meters"
        if hazard_type == "pedestrian_blindspot":
            return f"Pedestrian crossing {side}, {d} meters"
        if hazard_type == "stray_obstacle":
            return f"Stray animal {side}, slow down"
        if hazard_type == "lane_cutter":
            return f"Vehicle cutting in from {side}!"
        if hazard_type == "fast_vehicle":
            return f"Fast vehicle closing {side}, {d} meters"
        return f"Two-wheeler close {side}, {d} meters"


def score_tracks(
    tracks: List[TrackState], mode: OperatingMode, speed_kmh: float = 28.0
) -> Tuple[List[Detection], int, SeverityLevel, Optional[float], Optional[str], str]:
    """Score tracked hazards according to active VRU operating mode."""
    detections: List[Detection] = []
    min_ttc: Optional[float] = None
    best_alert: Optional[str] = None
    best_alert_score = 0

    for tr in tracks:
        htype = tr.hazard_type
        x1, y1, x2, y2 = tr.bbox
        cx = (x1 + x2) * 0.5
        zone = classify_zone(tr.bbox)

        # Promote fast-approaching vehicle in pedestrian mode
        if mode == "pedestrian" and htype in ("lane_cutter", "two_wheeler") and (tr.expansion_rate > 0.35 or y2 > 0.62):
            if htype == "lane_cutter":
                htype = "fast_vehicle"

        # Detect lateral cut-in toward ego center (0.5)
        moving_toward_ego = (cx < 0.48 and tr.lateral_velocity > 0.14) or (
            cx > 0.52 and tr.lateral_velocity < -0.14
        )
        if htype not in ("pothole", "speed_breaker", "pedestrian_blindspot") and moving_toward_ego and y2 > 0.45:
            htype = "lane_cutter"

        meta = HAZARD_CLASSES.get(htype, HAZARD_CLASSES["stray_obstacle"])
        distance_m = estimate_distance_m(tr.bbox, htype)
        ttc_sec = estimate_ttc_sec(tr.expansion_rate, distance_m, speed_kmh, htype)

        # Zone multiplier (lower-frame danger corridor prioritized)
        zone_mult = {
            "ego_lane": 1.18,
            "left_blindspot": 1.08 if mode == "two_wheeler" else 1.15,
            "right_blindspot": 1.08 if mode == "two_wheeler" else 1.15,
            "far_field": 0.62,
        }[zone]

        # Distance urgency (0..1)
        prox_factor = max(0.25, min(1.35, 1.0 - (distance_m - 6.0) / 38.0))
        # TTC urgency bonus
        ttc_bonus = 0.0
        if ttc_sec is not None:
            if ttc_sec < 1.3:
                ttc_bonus = 24.0
            elif ttc_sec < 2.2:
                ttc_bonus = 15.0
            elif ttc_sec < 3.5:
                ttc_bonus = 7.0

        exp_bonus = max(0.0, min(16.0, tr.expansion_rate * 18.0))
        mode_w = meta["rider_weight"] if mode == "two_wheeler" else meta["ped_weight"]

        raw_score = meta["base_severity"] * 0.62 * zone_mult * prox_factor * mode_w + ttc_bonus + exp_bonus
        raw_score += (tr.confidence - 0.5) * 14.0
        risk_score = int(max(12, min(99, round(raw_score))))
        severity = severity_from_score(risk_score)
        spoken = build_spoken_alert(htype, distance_m, cx, mode, severity)

        if ttc_sec is not None and zone != "far_field":
            min_ttc = ttc_sec if min_ttc is None else min(min_ttc, ttc_sec)

        if spoken and risk_score > best_alert_score and risk_score >= RISK_WARN_THRESHOLD:
            best_alert_score = risk_score
            best_alert = spoken

        detections.append(
            Detection(
                track_id=tr.track_id,
                hazard_type=htype,
                label=meta["label"],
                short_label=meta["short"],
                confidence=round(min(0.99, max(0.25, tr.confidence)), 2),
                bbox=BoundingBox(
                    x1=round(max(0.0, x1), 4),
                    y1=round(max(0.0, y1), 4),
                    x2=round(min(1.0, x2), 4),
                    y2=round(min(1.0, y2), 4),
                ),
                zone=zone,  # type: ignore[arg-type]
                distance_m=distance_m,
                ttc_sec=ttc_sec,
                expansion_rate=round(tr.expansion_rate, 3),
                lateral_velocity=round(tr.lateral_velocity, 3),
                risk_score=risk_score,
                severity=severity,
                color=meta["color"],
                recommended_action=meta["recommended_action"],
                spoken_alert=spoken,
            )
        )

    detections.sort(key=lambda d: d.risk_score, reverse=True)

    # Overall frame risk blends peak hazard + multi-hazard compounding
    if not detections:
        overall_risk = 8
    elif len(detections) == 1:
        overall_risk = detections[0].risk_score
    else:
        overall_risk = int(min(99, round(detections[0].risk_score + min(14, detections[1].risk_score * 0.16))))

    risk_level = severity_from_score(overall_risk)
    alert_priority = (
        "critical" if overall_risk >= RISK_CRITICAL_THRESHOLD else ("warn" if overall_risk >= RISK_WARN_THRESHOLD else "none")
    )

    return detections, overall_risk, risk_level, min_ttc, best_alert, alert_priority
