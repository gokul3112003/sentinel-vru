"""Video/Frame processing pipeline connecting VisionEngine, Tracker, RiskEngine, GPS & SQLite."""
from __future__ import annotations

import base64
import threading
import time
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

from app.config import LOG_SEVERITY_MIN
from app.core.database import insert_hazard, load_gps_traces, update_trip_stats
from app.core.risk_engine import score_tracks
from app.core.tracker import HazardTracker
from app.core.vision_engine import EdgeVisionEngine, draw_hud_overlay
from app.models.schemas import (
    FrameAnalysisResponse,
    GPSPoint,
    HazardLogCreate,
    OperatingMode,
)


class ProcessingSession:
    """Thread-safe pipeline wrapper managing inference, tracking, GPS interpolation, and deduplicated logging."""

    def __init__(self, vision_engine: EdgeVisionEngine) -> None:
        self.vision = vision_engine
        self.tracker = HazardTracker()
        self.lock = threading.Lock()
        self.traces = load_gps_traces()
        self.active_trace = self.traces.get("chennai_gps_trace") or [
            {"lat": 13.0055, "lng": 80.2422, "speed_kmh": 28.0, "corridor": "Adyar — Sardar Patel Rd — IIT Madras"}
        ]
        self.last_logged_at: Dict[str, float] = {}  # hazard_type -> unix time
        self.session_frames = 0
        self.session_risk_sum = 0.0
        self.session_max_risk = 0
        self.session_hazards_logged = 0
        self.session_critical = 0

    def reset(self) -> None:
        with self.lock:
            self.tracker.reset()
            self.vision.reset_temporal()
            self.last_logged_at.clear()
            self.session_frames = 0
            self.session_risk_sum = 0.0
            self.session_max_risk = 0
            self.session_hazards_logged = 0
            self.session_critical = 0
            self.traces = load_gps_traces()
            if "chennai_gps_trace" in self.traces:
                self.active_trace = self.traces["chennai_gps_trace"]

    def _gps_for_index(self, frame_index: int, override_lat: Optional[float], override_lng: Optional[float], override_corridor: Optional[str]) -> GPSPoint:
        pt = self.active_trace[frame_index % len(self.active_trace)]
        return GPSPoint(
            lat=override_lat if override_lat is not None else float(pt["lat"]),
            lng=override_lng if override_lng is not None else float(pt["lng"]),
            speed_kmh=float(pt.get("speed_kmh", 28.0)),
            corridor=override_corridor or str(pt.get("corridor", "Adyar — Sardar Patel Rd — IIT Madras")),
            timestamp=pt.get("timestamp"),
        )

    def analyze_frame(
        self,
        frame_bgr: np.ndarray,
        mode: OperatingMode = "two_wheeler",
        frame_index: int = 0,
        timestamp_sec: Optional[float] = None,
        trip_id: Optional[str] = None,
        source: str = "live_edge",
        return_annotated: bool = True,
        gps_lat: Optional[float] = None,
        gps_lng: Optional[float] = None,
        corridor: Optional[str] = None,
    ) -> FrameAnalysisResponse:
        with self.lock:
            ts = timestamp_sec if timestamp_sec is not None else (frame_index / 12.0)
            gps = self._gps_for_index(frame_index, gps_lat, gps_lng, corridor)

            raw_dets, inf_ms = self.vision.detect(frame_bgr)
            tracks = self.tracker.update(raw_dets, ts)
            detections, overall_risk, risk_level, min_ttc, active_alert, alert_priority = score_tracks(
                tracks, mode=mode, speed_kmh=gps.speed_kmh
            )

            # Auto-log highest severity hazard with cooldown deduplication
            logged_hazard_id: Optional[str] = None
            now_mono = time.monotonic()
            if detections:
                top = detections[0]
                if top.risk_score >= LOG_SEVERITY_MIN:
                    last_t = self.last_logged_at.get(top.hazard_type, -999.0)
                    if now_mono - last_t >= 3.2:
                        rec = insert_hazard(
                            HazardLogCreate(
                                hazard_type=top.hazard_type,
                                label=top.label,
                                severity=top.severity,
                                risk_score=top.risk_score,
                                distance_m=top.distance_m,
                                ttc_sec=top.ttc_sec,
                                lat=gps.lat,
                                lng=gps.lng,
                                corridor=gps.corridor,
                                mode=mode,
                                source=source,
                                confidence=top.confidence,
                                recommended_action=top.recommended_action,
                                trip_id=trip_id,
                            )
                        )
                        logged_hazard_id = rec.id
                        self.last_logged_at[top.hazard_type] = now_mono
                        self.session_hazards_logged += 1

            self.session_frames += 1
            self.session_risk_sum += overall_risk
            self.session_max_risk = max(self.session_max_risk, overall_risk)
            if alert_priority == "critical":
                self.session_critical += 1

            if trip_id and (self.session_frames % 5 == 0 or logged_hazard_id):
                avg_r = self.session_risk_sum / max(1, self.session_frames)
                update_trip_stats(
                    trip_id=trip_id,
                    frames_processed=self.session_frames,
                    avg_risk=avg_r,
                    max_risk=self.session_max_risk,
                    hazards_detected=self.session_hazards_logged,
                    critical_alerts=self.session_critical,
                )

            annotated_b64: Optional[str] = None
            if return_annotated:
                drawn = draw_hud_overlay(frame_bgr, detections, overall_risk, risk_level, mode, active_alert)
                ok, buf = cv2.imencode(".jpg", drawn, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if ok:
                    annotated_b64 = base64.b64encode(buf.tobytes()).decode("ascii")

            h, w = frame_bgr.shape[:2]
            return FrameAnalysisResponse(
                frame_index=frame_index,
                timestamp_sec=round(ts, 2),
                mode=mode,
                engine=self.vision.engine_name,
                device=self.vision.device,
                inference_ms=inf_ms,
                overall_risk=overall_risk,
                risk_level=risk_level,
                min_ttc_sec=min_ttc,
                detections=detections,
                active_alert=active_alert,
                alert_priority=alert_priority,  # type: ignore[arg-type]
                gps=gps,
                annotated_frame_b64=annotated_b64,
                frame_width=w,
                frame_height=h,
                logged_hazard_id=logged_hazard_id,
            )


def process_uploaded_video_summary(
    video_path: str,
    session: ProcessingSession,
    mode: OperatingMode,
    trip_id: str,
    source_name: str,
    sample_stride: int = 3,
    max_samples: int = 36,
) -> dict:
    """Scan an uploaded dashcam video clip and return timeline detections + peak frames."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Unable to open video file")

    fps = cap.get(cv2.CAP_PROP_FPS) or 15.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    stride = max(1, sample_stride, (total_frames // max_samples) if total_frames > max_samples * sample_stride else 1)

    session.reset()
    timeline = []
    peak_frame_b64 = None
    peak_risk = -1
    idx = 0
    processed = 0

    try:
        while processed < max_samples:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % stride == 0:
                frame = cv2.resize(frame, (640, 360))
                res = session.analyze_frame(
                    frame,
                    mode=mode,
                    frame_index=idx,
                    timestamp_sec=idx / max(1.0, fps),
                    trip_id=trip_id,
                    source=f"video_upload:{source_name[:28]}",
                    return_annotated=True,
                )
                timeline.append(
                    {
                        "frame_index": idx,
                        "timestamp_sec": res.timestamp_sec,
                        "overall_risk": res.overall_risk,
                        "risk_level": res.risk_level,
                        "min_ttc_sec": res.min_ttc_sec,
                        "active_alert": res.active_alert,
                        "hazard_count": len(res.detections),
                        "top_hazard": res.detections[0].short_label if res.detections else None,
                        "gps": res.gps.model_dump(),
                        "annotated_frame_b64": res.annotated_frame_b64,
                        "detections": [d.model_dump() for d in res.detections],
                    }
                )
                if res.overall_risk > peak_risk:
                    peak_risk = res.overall_risk
                    peak_frame_b64 = res.annotated_frame_b64
                processed += 1
            idx += 1
    finally:
        cap.release()

    avg_risk = round(session.session_risk_sum / max(1, session.session_frames), 1)
    trip = update_trip_stats(
        trip_id=trip_id,
        frames_processed=session.session_frames,
        avg_risk=avg_risk,
        max_risk=max(0, peak_risk),
        hazards_detected=session.session_hazards_logged,
        critical_alerts=session.session_critical,
        ended=True,
    )

    return {
        "trip": trip.model_dump() if trip else None,
        "frames_analyzed": processed,
        "duration_sec": round(total_frames / max(1.0, fps), 1),
        "peak_risk": max(0, peak_risk),
        "avg_risk": avg_risk,
        "hazards_logged": session.session_hazards_logged,
        "peak_frame_b64": peak_frame_b64,
        "timeline": timeline,
    }
