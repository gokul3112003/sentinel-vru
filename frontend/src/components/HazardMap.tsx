import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Flame, Map as MapIcon, Navigation, Download } from 'lucide-react';
import type { GPSPoint, HazardLogRecord } from '../types';

interface HazardMapProps {
  hazards: HazardLogRecord[];
  traces: Record<string, GPSPoint[]>;
  liveGps: GPSPoint | null;
  focusedHazard: HazardLogRecord | null;
  theme: 'night' | 'sunlight';
}

export const HazardMap: React.FC<HazardMapProps> = ({
  hazards,
  traces,
  liveGps,
  focusedHazard,
  theme,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const heatGroupRef = useRef<L.LayerGroup | null>(null);
  const pinGroupRef = useRef<L.LayerGroup | null>(null);
  const routeGroupRef = useRef<L.LayerGroup | null>(null);
  const egoMarkerRef = useRef<L.CircleMarker | null>(null);

  const [showHeatmap, setShowHeatmap] = useState(true);
  const [activeCity, setActiveCity] = useState<'chennai' | 'bengaluru'>('chennai');

  // Initialize Leaflet map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [13.001, 80.236],
      zoom: 14,
      zoomControl: true,
      attributionControl: true,
    });

    tileRef.current = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap',
    }).addTo(map);

    routeGroupRef.current = L.layerGroup().addTo(map);
    heatGroupRef.current = L.layerGroup().addTo(map);
    pinGroupRef.current = L.layerGroup().addTo(map);

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Re-draw OSM tile filter subtly for night vs sunlight readability
  useEffect(() => {
    if (!containerRef.current) return;
    const pane = containerRef.current.querySelector('.leaflet-tile-pane') as HTMLElement | null;
    if (pane) {
      pane.style.filter =
        theme === 'night' ? 'brightness(0.76) contrast(1.12) saturate(0.75)' : 'none';
    }
  }, [theme]);

  // Switch city trace view
  useEffect(() => {
    const map = mapRef.current;
    const routeGroup = routeGroupRef.current;
    if (!map || !routeGroup) return;
    routeGroup.clearLayers();

    const key = activeCity === 'chennai' ? 'chennai_gps_trace' : 'bengaluru_gps_trace';
    const pts = traces[key] || [];
    if (pts.length >= 2) {
      // Color each corridor segment based on nearby hazard risk
      for (let i = 0; i < pts.length - 1; i++) {
        const a = pts[i];
        const b = pts[i + 1];
        const midLat = (a.lat + b.lat) * 0.5;
        const midLng = (a.lng + b.lng) * 0.5;

        let localMaxRisk = 15;
        for (const h of hazards) {
          const dLat = h.lat - midLat;
          const dLng = h.lng - midLng;
          const distDeg = Math.sqrt(dLat * dLat + dLng * dLng);
          if (distDeg < 0.0042) {
            localMaxRisk = Math.max(localMaxRisk, h.risk_score);
          }
        }
        const segColor =
          localMaxRisk >= 72 ? '#dc2626' : localMaxRisk >= 45 ? '#f59e0b' : '#059669';

        L.polyline(
          [
            [a.lat, a.lng],
            [b.lat, b.lng],
          ],
          {
            color: segColor,
            weight: 6,
            opacity: 0.85,
          },
        ).addTo(routeGroup);
      }

      if (!focusedHazard) {
        const bounds = L.latLngBounds(pts.map((p) => [p.lat, p.lng] as [number, number]));
        map.fitBounds(bounds.pad(0.18));
      }
    } else if (activeCity === 'chennai') {
      map.setView([13.001, 80.236], 14);
    } else {
      map.setView([12.922, 77.634], 13);
    }
  }, [activeCity, traces, hazards, focusedHazard]);

  // Draw blackspot heat circles + hazard markers
  useEffect(() => {
    const heatGroup = heatGroupRef.current;
    const pinGroup = pinGroupRef.current;
    if (!heatGroup || !pinGroup) return;

    heatGroup.clearLayers();
    pinGroup.clearLayers();

    for (const h of hazards) {
      const col =
        h.severity === 'critical'
          ? '#dc2626'
          : h.severity === 'high'
            ? '#f59e0b'
            : h.severity === 'moderate'
              ? '#0ea5e9'
              : '#059669';

      if (showHeatmap && h.risk_score >= 45) {
        const radius = h.severity === 'critical' ? 230 : h.severity === 'high' ? 165 : 110;
        L.circle([h.lat, h.lng], {
          radius,
          color: col,
          weight: 1,
          opacity: 0.32,
          fillColor: col,
          fillOpacity: h.severity === 'critical' ? 0.24 : 0.16,
          interactive: false,
        }).addTo(heatGroup);
      }

      const marker = L.circleMarker([h.lat, h.lng], {
        radius: h.severity === 'critical' ? 8 : 6.5,
        color: '#ffffff',
        weight: 2,
        fillColor: col,
        fillOpacity: 0.96,
      });

      marker.bindPopup(
        `<div style="font-family:system-ui;font-size:12px;line-height:1.35;color:#111315;min-width:190px">
          <strong style="text-transform:uppercase;color:${col}">${h.severity} • Risk ${h.risk_score}</strong><br/>
          <strong>${h.label}</strong><br/>
          <span>${h.corridor}</span><br/>
          <span style="font-family:monospace;font-size:11px">${h.lat.toFixed(5)}, ${h.lng.toFixed(5)}</span><br/>
          <span style="font-size:11px;color:#374151">Dist: ${h.distance_m}m${h.ttc_sec !== null ? ` • TTC: ${h.ttc_sec}s` : ''}</span><br/>
          <em style="font-size:11px">${h.recommended_action}</em>
        </div>`,
      );
      marker.addTo(pinGroup);
    }
  }, [hazards, showHeatmap]);

  // Update live ego marker during playback / webcam
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !liveGps) return;
    if (!egoMarkerRef.current) {
      egoMarkerRef.current = L.circleMarker([liveGps.lat, liveGps.lng], {
        radius: 9,
        color: '#111315',
        weight: 3,
        fillColor: '#f8fafc',
        fillOpacity: 1,
      })
        .bindTooltip('Live Sentinel Unit', { direction: 'top' })
        .addTo(map);
    } else {
      egoMarkerRef.current.setLatLng([liveGps.lat, liveGps.lng]);
    }
  }, [liveGps]);

  // Pan to focused hazard clicked from feed
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !focusedHazard) return;
    map.setView([focusedHazard.lat, focusedHazard.lng], 16, { animate: true });
  }, [focusedHazard]);

  const exportHazardsJson = () => {
    const blob = new Blob([JSON.stringify({ exported_at: new Date().toISOString(), hazards }, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'sentinel-vru-crowd-hazards.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="card">
      <div className="card-head">
        <div className="card-title">
          <MapIcon size={15} />
          Offline-First Crowd Hazard Map (OSM)
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <button
            type="button"
            className={`tab-btn ${activeCity === 'chennai' ? 'active' : ''}`}
            onClick={() => setActiveCity('chennai')}
          >
            <Navigation size={11} />
            Chennai IITM
          </button>
          <button
            type="button"
            className={`tab-btn ${activeCity === 'bengaluru' ? 'active' : ''}`}
            onClick={() => setActiveCity('bengaluru')}
          >
            Bengaluru
          </button>
          <button
            type="button"
            className={`btn btn-sm ${showHeatmap ? 'btn-primary' : ''}`}
            onClick={() => setShowHeatmap((v) => !v)}
          >
            <Flame size={12} />
            Heatmap
          </button>
          <button type="button" className="btn btn-sm" onClick={exportHazardsJson}>
            <Download size={12} />
            Sync JSON
          </button>
        </div>
      </div>
      <div className="card-body">
        <div ref={containerRef} className="map-container" />
        <div className="map-legend">
          <span>
            <i className="legend-dot" style={{ background: '#059669' }} />
            Safe Stretch (&lt;45)
          </span>
          <span>
            <i className="legend-dot" style={{ background: '#f59e0b' }} />
            Caution / Pothole (45–71)
          </span>
          <span>
            <i className="legend-dot" style={{ background: '#dc2626' }} />
            VRU Blackspot (72+)
          </span>
          <span>
            <i className="legend-dot" style={{ background: '#0ea5e9' }} />
            Moderate / 2W Proximity
          </span>
          <span className="mono" style={{ marginLeft: 'auto', fontSize: 11 }}>
            {liveGps
              ? `GPS ${liveGps.lat.toFixed(4)}, ${liveGps.lng.toFixed(4)} • ${liveGps.speed_kmh} km/h`
              : `${hazards.length} cached pins (IndexedDB + SQLite)`}
          </span>
        </div>
      </div>
    </section>
  );
};
