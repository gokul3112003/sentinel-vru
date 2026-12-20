"""Pydantic schemas for Sentinel-VRU API."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

OperatingMode = Literal["two_wheeler", "pedestrian"]
SeverityLevel = Literal["low", "moderate", "high", "critical"]


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class Detection(BaseModel):
    track_id: int
    hazard_type: str
    label: str
    short_label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox  # normalized [0..1]
    zone: Literal["ego_lane", "left_blindspot", "right_blindspot", "far_field"]
    distance_m: float
    ttc_sec: Optional[float] = None
    expansion_rate: float = 0.0
    lateral_velocity: float = 0.0
    risk_score: int = Field(ge=0, le=100)
    severity: SeverityLevel
    color: str
    recommended_action: str
    spoken_alert: Optional[str] = None


class GPSPoint(BaseModel):
    lat: float
    lng: float
    speed_kmh: float = 28.0
    corridor: str = "Chennai — Adyar to IIT Madras"
    timestamp: Optional[str] = None


class FrameAnalysisResponse(BaseModel):
    frame_index: int
    timestamp_sec: float
    mode: OperatingMode
    engine: str
    device: str
    inference_ms: float
    overall_risk: int = Field(ge=0, le=100)
    risk_level: SeverityLevel
    min_ttc_sec: Optional[float] = None
    detections: list[Detection]
    active_alert: Optional[str] = None
    alert_priority: Literal["none", "warn", "critical"] = "none"
    gps: GPSPoint
    annotated_frame_b64: Optional[str] = None
    frame_width: int = 640
    frame_height: int = 360
    logged_hazard_id: Optional[str] = None


class HazardLogCreate(BaseModel):
    hazard_type: str
    label: str
    severity: SeverityLevel
    risk_score: int = Field(ge=0, le=100)
    distance_m: float
    ttc_sec: Optional[float] = None
    lat: float
    lng: float
    corridor: str = "Chennai Urban Corridor"
    mode: OperatingMode = "two_wheeler"
    source: str = "live_edge"
    confidence: float = 0.85
    recommended_action: str = ""
    trip_id: Optional[str] = None


class HazardLogRecord(HazardLogCreate):
    id: str
    timestamp: str
    synced: bool = False


class SyncPayload(BaseModel):
    hazard_ids: Optional[list[str]] = None
    hazards: Optional[list[HazardLogCreate]] = None


class TripCreate(BaseModel):
    mode: OperatingMode = "two_wheeler"
    corridor: str = "Adyar — Sardar Patel Rd — IIT Madras"
    source_name: str = "Sample Clip"


class TripSummary(BaseModel):
    id: str
    started_at: str
    ended_at: Optional[str] = None
    mode: OperatingMode
    corridor: str
    source_name: str
    frames_processed: int = 0
    avg_risk: float = 0.0
    max_risk: int = 0
    safety_score: int = 100
    hazards_detected: int = 0
    hazards_avoided: int = 0
    critical_alerts: int = 0


class AnalyticsSummary(BaseModel):
    trip_safety_score: int
    total_hazards: int
    unsynced_hazards: int
    hazards_avoided_estimate: int
    critical_count: int
    high_count: int
    moderate_count: int
    low_count: int
    avg_risk_score: float
    by_type: dict[str, int]
    top_corridors: list[dict]
    recent_trips: list[TripSummary]
    engine_status: dict


class SampleVideoInfo(BaseModel):
    id: str
    title: str
    description: str
    corridor: str
    mode_recommended: OperatingMode
    duration_sec: float
    fps: float
    frames: int
    filename: str
    video_url: str
    hazards_featured: list[str]
