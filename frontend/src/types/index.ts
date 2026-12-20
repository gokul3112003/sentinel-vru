export type OperatingMode = 'two_wheeler' | 'pedestrian';
export type SeverityLevel = 'low' | 'moderate' | 'high' | 'critical';
export type ThemeMode = 'night' | 'sunlight';

export interface BoundingBox {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface Detection {
  track_id: number;
  hazard_type: string;
  label: string;
  short_label: string;
  confidence: number;
  bbox: BoundingBox;
  zone: 'ego_lane' | 'left_blindspot' | 'right_blindspot' | 'far_field';
  distance_m: number;
  ttc_sec: number | null;
  expansion_rate: number;
  lateral_velocity: number;
  risk_score: number;
  severity: SeverityLevel;
  color: string;
  recommended_action: string;
  spoken_alert: string | null;
}

export interface GPSPoint {
  lat: number;
  lng: number;
  speed_kmh: number;
  corridor: string;
  timestamp?: string;
}

export interface FrameAnalysisResponse {
  frame_index: number;
  timestamp_sec: number;
  mode: OperatingMode;
  engine: string;
  device: string;
  inference_ms: number;
  overall_risk: number;
  risk_level: SeverityLevel;
  min_ttc_sec: number | null;
  detections: Detection[];
  active_alert: string | null;
  alert_priority: 'none' | 'warn' | 'critical';
  gps: GPSPoint;
  annotated_frame_b64?: string | null;
  frame_width: number;
  frame_height: number;
  logged_hazard_id?: string | null;
}

export interface HazardLogRecord {
  id: string;
  hazard_type: string;
  label: string;
  severity: SeverityLevel;
  risk_score: number;
  distance_m: number;
  ttc_sec: number | null;
  lat: number;
  lng: number;
  corridor: string;
  mode: OperatingMode;
  source: string;
  confidence: number;
  recommended_action: string;
  trip_id?: string | null;
  timestamp: string;
  synced: boolean;
}

export interface TripSummary {
  id: string;
  started_at: string;
  ended_at?: string | null;
  mode: OperatingMode;
  corridor: string;
  source_name: string;
  frames_processed: number;
  avg_risk: number;
  max_risk: number;
  safety_score: number;
  hazards_detected: number;
  hazards_avoided: number;
  critical_alerts: number;
}

export interface CorridorStat {
  corridor: string;
  hazards: number;
  avg_risk: number;
  max_risk: number;
  critical: number;
}

export interface EngineStatus {
  engine: string;
  device: string;
  onnx_model_present: boolean;
  onnx_model_path: string;
  vram_cap_mb: number;
  conf_threshold: number;
  input_size: number;
  supported_hazards: string[];
}

export interface AnalyticsSummary {
  trip_safety_score: number;
  total_hazards: number;
  unsynced_hazards: number;
  hazards_avoided_estimate: number;
  critical_count: number;
  high_count: number;
  moderate_count: number;
  low_count: number;
  avg_risk_score: number;
  by_type: Record<string, number>;
  top_corridors: CorridorStat[];
  recent_trips: TripSummary[];
  engine_status: EngineStatus;
}

export interface SampleVideoInfo {
  id: string;
  title: string;
  description: string;
  corridor: string;
  mode_recommended: OperatingMode;
  duration_sec: number;
  fps: number;
  frames: number;
  filename: string;
  video_url: string;
  hazards_featured: string[];
  exists: boolean;
  size_kb: number;
}

export interface UploadedTimelineFrame {
  frame_index: number;
  timestamp_sec: number;
  overall_risk: number;
  risk_level: SeverityLevel;
  min_ttc_sec: number | null;
  active_alert: string | null;
  hazard_count: number;
  top_hazard: string | null;
  gps: GPSPoint;
  annotated_frame_b64: string | null;
  detections: Detection[];
}

export interface VideoScanResult {
  trip: TripSummary | null;
  frames_analyzed: number;
  duration_sec: number;
  peak_risk: number;
  avg_risk: number;
  hazards_logged: number;
  peak_frame_b64: string | null;
  timeline: UploadedTimelineFrame[];
}
