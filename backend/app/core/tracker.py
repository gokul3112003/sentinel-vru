"""Lightweight IoU + centroid tracker for temporal expansion rate & lane-cut velocity."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class RawDetection:
    hazard_type: str
    confidence: float
    bbox: Tuple[float, float, float, float]  # normalized x1, y1, x2, y2


@dataclass
class TrackState:
    track_id: int
    hazard_type: str
    bbox: Tuple[float, float, float, float]
    confidence: float
    prev_area: float
    prev_cx: float
    prev_cy: float
    expansion_rate: float = 0.0   # fractional area growth per second
    lateral_velocity: float = 0.0  # normalized x-units per second (+right, -left)
    age: int = 1
    missed: int = 0
    last_time: float = 0.0


def _iou(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(1e-6, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1e-6, (bx2 - bx1) * (by2 - by1))
    return inter / (area_a + area_b - inter)


class HazardTracker:
    """Fast edge-friendly tracker (zero GPU overhead) for TTC & lane-cutting cues."""

    def __init__(self, max_missed: int = 5, iou_threshold: float = 0.22):
        self.next_id = 1
        self.max_missed = max_missed
        self.iou_threshold = iou_threshold
        self.tracks: Dict[int, TrackState] = {}

    def reset(self) -> None:
        self.tracks.clear()
        self.next_id = 1

    def update(self, detections: List[RawDetection], timestamp_sec: float) -> List[TrackState]:
        matched_tracks: set[int] = set()
        active_states: List[TrackState] = []

        for det in detections:
            x1, y1, x2, y2 = det.bbox
            area = max(1e-5, (x2 - x1) * (y2 - y1))
            cx = (x1 + x2) * 0.5
            cy = (y1 + y2) * 0.5

            best_id = None
            best_score = 0.0
            for tid, tr in self.tracks.items():
                if tid in matched_tracks:
                    continue
                iou = _iou(tr.bbox, det.bbox)
                dist = ((tr.prev_cx - cx) ** 2 + (tr.prev_cy - cy) ** 2) ** 0.5
                # Allow centroid fallback for fast lane-cutters & small potholes
                score = iou if iou >= self.iou_threshold else (0.28 - dist if dist < 0.14 and tr.hazard_type == det.hazard_type else 0.0)
                if score > best_score:
                    best_score = score
                    best_id = tid

            if best_id is not None:
                tr = self.tracks[best_id]
                dt = max(0.05, timestamp_sec - tr.last_time)
                raw_exp = (area - tr.prev_area) / (tr.prev_area * dt)
                raw_lat = (cx - tr.prev_cx) / dt
                # Exponential smoothing to suppress frame jitter
                tr.expansion_rate = 0.45 * tr.expansion_rate + 0.55 * max(-2.0, min(6.0, raw_exp))
                tr.lateral_velocity = 0.45 * tr.lateral_velocity + 0.55 * raw_lat
                tr.bbox = det.bbox
                tr.confidence = 0.35 * tr.confidence + 0.65 * det.confidence
                tr.prev_area = area
                tr.prev_cx = cx
                tr.prev_cy = cy
                tr.age += 1
                tr.missed = 0
                tr.last_time = timestamp_sec
                # Promote vehicle class if strong lane cut detected
                if det.hazard_type == "lane_cutter" or (
                    tr.hazard_type == "lane_cutter" and abs(tr.lateral_velocity) > 0.16
                ):
                    tr.hazard_type = "lane_cutter"
                else:
                    tr.hazard_type = det.hazard_type
                matched_tracks.add(best_id)
                active_states.append(tr)
            else:
                tid = self.next_id
                self.next_id += 1
                tr = TrackState(
                    track_id=tid,
                    hazard_type=det.hazard_type,
                    bbox=det.bbox,
                    confidence=det.confidence,
                    prev_area=area,
                    prev_cx=cx,
                    prev_cy=cy,
                    expansion_rate=0.0,
                    lateral_velocity=0.0,
                    age=1,
                    missed=0,
                    last_time=timestamp_sec,
                )
                self.tracks[tid] = tr
                matched_tracks.add(tid)
                active_states.append(tr)

        stale = []
        for tid, tr in self.tracks.items():
            if tid not in matched_tracks:
                tr.missed += 1
                if tr.missed > self.max_missed:
                    stale.append(tid)
        for tid in stale:
            del self.tracks[tid]

        return active_states
