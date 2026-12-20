import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Camera,
  CameraOff,
  Cpu,
  Film,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
  Upload,
  Volume2,
} from 'lucide-react';
import {
  analyzeFrameBlob,
  buildWsUrl,
  resetSession,
  scanUploadedVideo,
  startTrip,
} from '../lib/api';
import { voiceEngine } from '../lib/speech';
import type {
  FrameAnalysisResponse,
  GPSPoint,
  OperatingMode,
  SampleVideoInfo,
  UploadedTimelineFrame,
  VideoScanResult,
} from '../types';

type InputSource = 'sample' | 'upload' | 'webcam';

interface VisionHUDProps {
  mode: OperatingMode;
  samples: SampleVideoInfo[];
  engineLabel: string;
  deviceLabel: string;
  onHazardLogged: () => void;
  onLiveGps: (gps: GPSPoint) => void;
}

export const VisionHUD: React.FC<VisionHUDProps> = ({
  mode,
  samples,
  engineLabel,
  deviceLabel,
  onHazardLogged,
  onLiveGps,
}) => {
  const [source, setSource] = useState<InputSource>('sample');
  const [selectedSampleId, setSelectedSampleId] = useState<string>('');
  const [playing, setPlaying] = useState(false);
  const [frameIdx, setFrameIdx] = useState(0);
  const [currentResult, setCurrentResult] = useState<FrameAnalysisResponse | null>(null);
  const [annotatedSrc, setAnnotatedSrc] = useState<string | null>(null);
  const [tripId, setTripId] = useState<string | null>(null);

  // Upload state
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<VideoScanResult | null>(null);
  const [scanIdx, setScanIdx] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Webcam state
  const [camActive, setCamActive] = useState(false);
  const [camError, setCamError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const captureCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<number | null>(null);
  const busyRef = useRef(false);
  const frameCounterRef = useRef(0);

  // Default to first sample clip
  useEffect(() => {
    if (!selectedSampleId && samples.length > 0) {
      setSelectedSampleId(samples[0].id);
    }
  }, [samples, selectedSampleId]);

  const stopAll = useCallback(() => {
    setPlaying(false);
    setCamActive(false);
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    busyRef.current = false;
  }, []);

  useEffect(() => () => stopAll(), [stopAll]);

  // Fetch single analyzed frame from sample clip (codec-agnostic)
  const fetchSampleFrame = useCallback(
    async (sampleId: string, idx: number, activeTripId: string | null) => {
      if (busyRef.current) return;
      busyRef.current = true;
      try {
        const q = new URLSearchParams({
          mode,
          return_annotated: 'true',
        });
        if (activeTripId) q.set('trip_id', activeTripId);
        const res = await fetch(`/api/samples/videos/${sampleId}/frame/${idx}?${q.toString()}`);
        if (!res.ok) return;
        const data: FrameAnalysisResponse = await res.json();
        setCurrentResult(data);
        if (data.annotated_frame_b64) {
          setAnnotatedSrc(`data:image/jpeg;base64,${data.annotated_frame_b64}`);
        }
        onLiveGps(data.gps);
        if (data.active_alert) {
          voiceEngine.speak(data.active_alert, data.alert_priority);
        }
        if (data.logged_hazard_id) {
          onHazardLogged();
        }
      } finally {
        busyRef.current = false;
      }
    },
    [mode, onHazardLogged, onLiveGps],
  );

  // Load initial preview frame when sample selected
  useEffect(() => {
    if (source === 'sample' && selectedSampleId && !playing) {
      fetchSampleFrame(selectedSampleId, frameIdx, null);
    }
  }, [source, selectedSampleId, mode]); // eslint-disable-line react-hooks/exhaustive-deps

  // Sample clip playback loop
  useEffect(() => {
    if (source !== 'sample' || !playing || !selectedSampleId) return;
    const sample = samples.find((s) => s.id === selectedSampleId);
    const totalFrames = sample?.frames ?? 120;
    const id = window.setInterval(() => {
      setFrameIdx((prev) => {
        const next = (prev + 2) % totalFrames;
        fetchSampleFrame(selectedSampleId, next, tripId);
        return next;
      });
    }, 240);
    timerRef.current = id;
    return () => window.clearInterval(id);
  }, [source, playing, selectedSampleId, samples, fetchSampleFrame, tripId]);

  const handleTogglePlay = async () => {
    if (playing) {
      setPlaying(false);
      return;
    }
    const sample = samples.find((s) => s.id === selectedSampleId);
    if (!tripId && sample) {
      try {
        await resetSession();
        const t = await startTrip(mode, sample.corridor, sample.title);
        setTripId(t.id);
      } catch {
        // continue without trip tracking
      }
    }
    setPlaying(true);
  };

  const handleRestartSample = async () => {
    setPlaying(false);
    setFrameIdx(0);
    await resetSession();
    setTripId(null);
    if (selectedSampleId) {
      fetchSampleFrame(selectedSampleId, 0, null);
    }
  };

  const handleUploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    stopAll();
    setUploadError(null);
    setScanning(true);
    setScanResult(null);
    setScanIdx(0);
    try {
      const res = await scanUploadedVideo(file, mode, `Uploaded: ${file.name}`);
      setScanResult(res);
      if (res.timeline.length > 0) {
        applyTimelineFrame(res.timeline[0]);
      }
      onHazardLogged();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Failed to process uploaded video');
    } finally {
      setScanning(false);
      e.target.value = '';
    }
  };

  const applyTimelineFrame = (tf: UploadedTimelineFrame) => {
    if (tf.annotated_frame_b64) {
      setAnnotatedSrc(`data:image/jpeg;base64,${tf.annotated_frame_b64}`);
    }
    onLiveGps(tf.gps);
    setCurrentResult({
      frame_index: tf.frame_index,
      timestamp_sec: tf.timestamp_sec,
      mode,
      engine: engineLabel,
      device: deviceLabel,
      inference_ms: 0,
      overall_risk: tf.overall_risk,
      risk_level: tf.risk_level,
      min_ttc_sec: tf.min_ttc_sec,
      detections: tf.detections,
      active_alert: tf.active_alert,
      alert_priority:
        tf.overall_risk >= 72 ? 'critical' : tf.overall_risk >= 45 ? 'warn' : 'none',
      gps: tf.gps,
      frame_width: 640,
      frame_height: 360,
    });
    if (tf.active_alert) {
      voiceEngine.speak(
        tf.active_alert,
        tf.overall_risk >= 72 ? 'critical' : 'warn',
      );
    }
  };

  const startWebcam = async () => {
    stopAll();
    setCamError(null);
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 360 }, facingMode: 'environment' },
        audio: false,
      });
      streamRef.current = media;
      if (videoRef.current) {
        videoRef.current.srcObject = media;
        await videoRef.current.play();
      }
      await resetSession();
      const t = await startTrip(mode, 'Live Webcam / Helmet Cam Feed', 'Live Camera').catch(() => null);
      const activeTrip = t?.id ?? null;
      setTripId(activeTrip);
      setCamActive(true);

      // Connect WebSocket for low-latency analysis (with HTTP POST fallback)
      try {
        const ws = new WebSocket(buildWsUrl());
        wsRef.current = ws;
        ws.onmessage = (ev) => {
          const data: FrameAnalysisResponse = JSON.parse(ev.data);
          setCurrentResult(data);
          if (data.annotated_frame_b64) {
            setAnnotatedSrc(`data:image/jpeg;base64,${data.annotated_frame_b64}`);
          }
          onLiveGps(data.gps);
          if (data.active_alert) {
            voiceEngine.speak(data.active_alert, data.alert_priority);
          }
          if (data.logged_hazard_id) {
            onHazardLogged();
          }
          busyRef.current = false;
        };
      } catch {
        wsRef.current = null;
      }

      timerRef.current = window.setInterval(async () => {
        const video = videoRef.current;
        const canvas = captureCanvasRef.current;
        if (!video || !canvas || video.readyState < 2 || busyRef.current) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const idx = frameCounterRef.current++;
        busyRef.current = true;

        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
          wsRef.current.send(
            JSON.stringify({
              frame_b64: dataUrl,
              mode,
              frame_index: idx,
              timestamp_sec: idx / 4.0,
              trip_id: activeTrip,
              source: 'webcam_live',
              return_annotated: true,
            }),
          );
        } else {
          canvas.toBlob(async (blob) => {
            try {
              if (!blob) return;
              const data = await analyzeFrameBlob(blob, {
                mode,
                frameIndex: idx,
                timestampSec: idx / 4.0,
                tripId: activeTrip ?? undefined,
                source: 'webcam_live',
                returnAnnotated: true,
              });
              setCurrentResult(data);
              if (data.annotated_frame_b64) {
                setAnnotatedSrc(`data:image/jpeg;base64,${data.annotated_frame_b64}`);
              }
              onLiveGps(data.gps);
              if (data.active_alert) voiceEngine.speak(data.active_alert, data.alert_priority);
              if (data.logged_hazard_id) onHazardLogged();
            } finally {
              busyRef.current = false;
            }
          }, 'image/jpeg', 0.72);
        }
      }, 260);
    } catch (err) {
      setCamError(
        err instanceof Error
          ? `${err.message}. Try using the bundled Indian sample clips or upload a video.`
          : 'Camera permission unavailable.',
      );
      setCamActive(false);
    }
  };

  const overallRisk = currentResult?.overall_risk ?? 8;
  const riskClass = overallRisk >= 72 ? 'risk-critical' : overallRisk >= 45 ? 'risk-warn' : '';
  const riskColor = overallRisk >= 72 ? '#dc2626' : overallRisk >= 45 ? '#f59e0b' : '#059669';

  return (
    <section className="card">
      <div className="card-head">
        <div className="card-title">
          <ShieldAlert size={15} />
          Edge Vision Alert HUD
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <span className="chip">
            <Cpu size={11} />
            {currentResult?.engine ?? engineLabel} ({currentResult?.device ?? deviceLabel})
          </span>
          <div className="tabs">
            <button
              type="button"
              className={`tab-btn ${source === 'sample' ? 'active' : ''}`}
              onClick={() => {
                stopAll();
                setSource('sample');
              }}
            >
              <Film size={12} />
              Sample Clips
            </button>
            <button
              type="button"
              className={`tab-btn ${source === 'upload' ? 'active' : ''}`}
              onClick={() => {
                stopAll();
                setSource('upload');
              }}
            >
              <Upload size={12} />
              Upload Video
            </button>
            <button
              type="button"
              className={`tab-btn ${source === 'webcam' ? 'active' : ''}`}
              onClick={() => {
                stopAll();
                setSource('webcam');
              }}
            >
              <Camera size={12} />
              Live Webcam
            </button>
          </div>
        </div>
      </div>

      <div className="card-body">
        {/* Main Viewport */}
        <div className={`viewport-wrap ${riskClass}`}>
          {/* Hidden capture helpers for live webcam */}
          <video ref={videoRef} muted playsInline style={{ display: 'none' }} />
          <canvas ref={captureCanvasRef} width={640} height={360} style={{ display: 'none' }} />

          {annotatedSrc ? (
            <img src={annotatedSrc} alt="Sentinel-VRU Annotated Hazard Feed" className="viewport-media" />
          ) : (
            <div className="viewport-placeholder">
              <ShieldAlert size={36} color="#f59e0b" />
              <div style={{ fontWeight: 800, fontSize: 14 }}>
                {source === 'webcam'
                  ? 'Press Start Camera to begin live edge-AI protection'
                  : source === 'upload'
                    ? 'Upload an Indian dashcam / helmet-cam clip (MP4, WebM, MOV)'
                    : 'Select a bundled Indian road scenario and press Play'}
              </div>
              <div style={{ fontSize: 12, color: '#94a3b8' }}>
                VRAM strictly capped &lt; 3 GB • Automatic CPU fallback
              </div>
            </div>
          )}
        </div>

        {/* Active Spoken Alert Banner */}
        <div
          className={`alert-banner ${
            currentResult?.alert_priority === 'critical'
              ? 'critical'
              : currentResult?.alert_priority === 'warn'
                ? 'warn'
                : ''
          }`}
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <Volume2 size={17} />
            {currentResult?.active_alert
              ? currentResult.active_alert
              : mode === 'two_wheeler'
                ? 'CLEAR LANE — Two-Wheeler Shield Monitoring Forward & Blind Spots'
                : 'CLEAR CROSSING — Pedestrian Safe-Walk Monitoring Approaching Vehicles'}
          </span>
          <span className="mono" style={{ fontSize: 12, opacity: 0.9 }}>
            {currentResult?.inference_ms ? `${currentResult.inference_ms.toFixed(1)} ms` : 'READY'}
          </span>
        </div>

        {/* HUD Telemetry KPI Strip */}
        <div className="kpi-grid">
          <div className="kpi-box">
            <span className="kpi-label">Dynamic Risk Score</span>
            <span className="kpi-val mono" style={{ color: riskColor }}>
              {overallRisk}
              <span style={{ fontSize: 13, color: 'var(--ink-muted)' }}>/100</span>
            </span>
            <div className="risk-meter">
              <div
                className="risk-meter-fill"
                style={{ width: `${overallRisk}%`, background: riskColor }}
              />
            </div>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Min TTC Proxy</span>
            <span
              className="kpi-val mono"
              style={{
                color:
                  currentResult?.min_ttc_sec !== null && currentResult?.min_ttc_sec !== undefined && currentResult.min_ttc_sec < 1.6
                    ? '#dc2626'
                    : 'var(--ink)',
              }}
            >
              {currentResult?.min_ttc_sec !== null && currentResult?.min_ttc_sec !== undefined
                ? `${currentResult.min_ttc_sec.toFixed(1)}s`
                : '--'}
            </span>
            <span className="kpi-sub">Bbox expansion + speed</span>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Active Hazards</span>
            <span className="kpi-val mono">{currentResult?.detections.length ?? 0}</span>
            <span className="kpi-sub">
              {currentResult?.detections[0]?.short_label ?? 'None in danger zone'}
            </span>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Corridor Speed</span>
            <span className="kpi-val mono">
              {currentResult?.gps.speed_kmh?.toFixed(0) ?? '28'}
              <span style={{ fontSize: 12, color: 'var(--ink-muted)' }}> km/h</span>
            </span>
            <span className="kpi-sub">
              {mode === 'two_wheeler' ? 'Rider Mode' : 'Safe-Walk Mode'}
            </span>
          </div>
        </div>

        {/* Source-Specific Controls */}
        {source === 'sample' && (
          <>
            <div className="controls-row">
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  type="button"
                  className={`btn ${playing ? 'btn-danger' : 'btn-primary'}`}
                  onClick={handleTogglePlay}
                >
                  {playing ? <Pause size={15} /> : <Play size={15} />}
                  {playing ? 'Pause Edge Stream' : 'Play & Detect'}
                </button>
                <button type="button" className="btn" onClick={handleRestartSample}>
                  <RotateCcw size={14} />
                  Restart
                </button>
              </div>
              <span className="mono" style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
                Frame {frameIdx} • t={currentResult?.timestamp_sec?.toFixed(1) ?? '0.0'}s
              </span>
            </div>

            <div className="sample-grid">
              {samples.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  className={`sample-card ${selectedSampleId === s.id ? 'active' : ''}`}
                  onClick={() => {
                    setPlaying(false);
                    setFrameIdx(0);
                    setTripId(null);
                    setSelectedSampleId(s.id);
                    fetchSampleFrame(s.id, 0, null);
                  }}
                >
                  <div className="sample-title">{s.title}</div>
                  <div className="sample-desc">{s.description}</div>
                  <div className="mono" style={{ fontSize: 10.5, color: 'var(--amber)', marginTop: 2 }}>
                    {s.duration_sec}s • {s.mode_recommended === 'pedestrian' ? 'Pedestrian' : '2W Rider'} • {s.size_kb} KB
                  </div>
                </button>
              ))}
            </div>
          </>
        )}

        {source === 'upload' && (
          <div style={{ marginTop: 12 }}>
            <div className="controls-row">
              <label className="btn btn-primary" style={{ cursor: scanning ? 'wait' : 'pointer' }}>
                <Upload size={14} />
                {scanning ? 'Analyzing Dashcam Clip…' : 'Choose MP4 / WebM / MOV Clip'}
                <input
                  type="file"
                  accept="video/mp4,video/webm,video/quicktime,video/x-msvideo,.mkv"
                  onChange={handleUploadFile}
                  disabled={scanning}
                  style={{ display: 'none' }}
                />
              </label>
              {scanResult && (
                <span className="mono" style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
                  Scanned {scanResult.frames_analyzed} frames • Peak Risk {scanResult.peak_risk} • Logged{' '}
                  {scanResult.hazards_logged} hazards
                </span>
              )}
            </div>
            {uploadError && (
              <div style={{ marginTop: 8, color: 'var(--crimson)', fontSize: 12.5, fontWeight: 700 }}>
                {uploadError}
              </div>
            )}
            {scanResult && scanResult.timeline.length > 0 && (
              <div style={{ marginTop: 10 }}>
                <input
                  type="range"
                  min={0}
                  max={scanResult.timeline.length - 1}
                  value={scanIdx}
                  onChange={(e) => {
                    const i = Number(e.target.value);
                    setScanIdx(i);
                    applyTimelineFrame(scanResult.timeline[i]);
                  }}
                  style={{ width: '100%' }}
                />
                <div className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)', display: 'flex', justifyContent: 'space-between' }}>
                  <span>0.0s</span>
                  <span>
                    Frame {scanResult.timeline[scanIdx].frame_index} ({scanResult.timeline[scanIdx].timestamp_sec.toFixed(1)}s)
                  </span>
                  <span>{scanResult.duration_sec.toFixed(1)}s</span>
                </div>
              </div>
            )}
          </div>
        )}

        {source === 'webcam' && (
          <div style={{ marginTop: 12 }}>
            <div className="controls-row">
              {!camActive ? (
                <button type="button" className="btn btn-primary" onClick={startWebcam}>
                  <Camera size={15} />
                  Start Live Camera
                </button>
              ) : (
                <button type="button" className="btn btn-danger" onClick={stopAll}>
                  <CameraOff size={15} />
                  Stop Camera
                </button>
              )}
              <span style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
                Mount phone or laptop camera facing road lane; alerts speak automatically.
              </span>
            </div>
            {camError && (
              <div style={{ marginTop: 8, color: 'var(--amber)', fontSize: 12.5, fontWeight: 700 }}>
                {camError}
              </div>
            )}
          </div>
        )}

        {/* Active Frame Detection Pills */}
        {currentResult && currentResult.detections.length > 0 && (
          <div style={{ marginTop: 12, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {currentResult.detections.slice(0, 6).map((d) => (
              <div
                key={`${d.track_id}-${d.hazard_type}`}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  padding: '5px 9px',
                  borderRadius: 5,
                  background: 'var(--bg-input)',
                  border: `1px solid ${d.severity === 'critical' ? '#dc2626' : d.color}`,
                  fontSize: 11.5,
                  fontWeight: 700,
                }}
              >
                <span className={`severity-tag ${d.severity}`}>{d.risk_score}</span>
                <span>{d.short_label}</span>
                <span className="mono" style={{ color: 'var(--ink-muted)' }}>
                  {d.distance_m.toFixed(0)}m{d.ttc_sec !== null ? ` / ${d.ttc_sec.toFixed(1)}s` : ''}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
};
