import type {
  AnalyticsSummary,
  FrameAnalysisResponse,
  GPSPoint,
  HazardLogRecord,
  OperatingMode,
  SampleVideoInfo,
  TripSummary,
  VideoScanResult,
} from '../types';

const API_BASE = '';

export async function fetchHealth(): Promise<{ status: string; engine: AnalyticsSummary['engine_status'] }> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error('Backend health check failed');
  return res.json();
}

export async function fetchSampleVideos(): Promise<SampleVideoInfo[]> {
  const res = await fetch(`${API_BASE}/api/samples/videos`);
  if (!res.ok) throw new Error('Failed to load sample videos');
  const data = await res.json();
  return data.videos;
}

export async function fetchGpsTraces(): Promise<Record<string, GPSPoint[]>> {
  const res = await fetch(`${API_BASE}/api/samples/traces`);
  if (!res.ok) throw new Error('Failed to load GPS traces');
  const data = await res.json();
  return data.traces;
}

export async function resetSession(): Promise<void> {
  await fetch(`${API_BASE}/api/session/reset`, { method: 'POST' });
}

export async function startTrip(mode: OperatingMode, corridor: string, sourceName: string): Promise<TripSummary> {
  const res = await fetch(`${API_BASE}/api/trips`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, corridor, source_name: sourceName }),
  });
  if (!res.ok) throw new Error('Failed to start trip');
  return res.json();
}

export async function fetchHazards(params?: {
  severity?: string;
  hazard_type?: string;
  limit?: number;
}): Promise<HazardLogRecord[]> {
  const q = new URLSearchParams();
  if (params?.limit) q.set('limit', String(params.limit));
  if (params?.severity) q.set('severity', params.severity);
  if (params?.hazard_type) q.set('hazard_type', params.hazard_type);
  const res = await fetch(`${API_BASE}/api/hazards?${q.toString()}`);
  if (!res.ok) throw new Error('Failed to load hazards');
  const data = await res.json();
  return data.hazards;
}

export async function syncHazards(hazardIds?: string[]): Promise<{ synced_count: number; timestamp: string }> {
  const res = await fetch(`${API_BASE}/api/hazards/sync`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ hazard_ids: hazardIds ?? null }),
  });
  if (!res.ok) throw new Error('Sync failed');
  return res.json();
}

export async function clearLiveHazards(): Promise<{ removed: number }> {
  const res = await fetch(`${API_BASE}/api/hazards/live`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Clear live hazards failed');
  return res.json();
}

export async function fetchAnalytics(): Promise<AnalyticsSummary> {
  const res = await fetch(`${API_BASE}/api/analytics/summary`);
  if (!res.ok) throw new Error('Failed to fetch analytics');
  return res.json();
}

export async function analyzeFrameBlob(
  blob: Blob,
  opts: {
    mode: OperatingMode;
    frameIndex: number;
    timestampSec: number;
    tripId?: string;
    source: string;
    corridor?: string;
    returnAnnotated?: boolean;
  },
): Promise<FrameAnalysisResponse> {
  const fd = new FormData();
  fd.append('file', blob, 'frame.jpg');
  fd.append('mode', opts.mode);
  fd.append('frame_index', String(opts.frameIndex));
  fd.append('timestamp_sec', String(opts.timestampSec));
  if (opts.tripId) fd.append('trip_id', opts.tripId);
  fd.append('source', opts.source);
  if (opts.corridor) fd.append('corridor', opts.corridor);
  fd.append('return_annotated', String(opts.returnAnnotated ?? false));

  const res = await fetch(`${API_BASE}/api/analyze/frame`, {
    method: 'POST',
    body: fd,
  });
  if (!res.ok) throw new Error('Frame analysis error');
  return res.json();
}

export async function scanUploadedVideo(
  file: File,
  mode: OperatingMode,
  corridor = 'Uploaded Indian Dashcam Clip',
): Promise<VideoScanResult> {
  const fd = new FormData();
  fd.append('file', file);
  fd.append('mode', mode);
  fd.append('corridor', corridor);
  const res = await fetch(`${API_BASE}/api/analyze/video`, {
    method: 'POST',
    body: fd,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Video upload failed' }));
    throw new Error(err.detail || 'Video upload failed');
  }
  return res.json();
}

export function municipalReportJsonUrl(): string {
  return `${API_BASE}/api/reports/municipal.json`;
}

export function municipalReportPdfUrl(): string {
  return `${API_BASE}/api/reports/municipal.pdf`;
}

export function buildWsUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/api/ws/stream`;
}
