import React from 'react';
import { BarChart3, Download, FileJson, FileText, ShieldCheck } from 'lucide-react';
import { municipalReportJsonUrl, municipalReportPdfUrl } from '../lib/api';
import type { AnalyticsSummary } from '../types';

interface AnalyticsPanelProps {
  analytics: AnalyticsSummary | null;
}

const TYPE_LABELS: Record<string, { label: string; color: string }> = {
  lane_cutter: { label: 'Lane Cutters', color: '#dc2626' },
  pedestrian_blindspot: { label: 'Blind-Spot Ped.', color: '#ef4444' },
  fast_vehicle: { label: 'Fast Vehicles', color: '#b91c1c' },
  stray_obstacle: { label: 'Stray / Obstacle', color: '#ea580c' },
  pothole: { label: 'Potholes', color: '#f59e0b' },
  speed_breaker: { label: 'Speed Breakers', color: '#eab308' },
  two_wheeler: { label: 'Two-Wheelers', color: '#0ea5e9' },
};

export const AnalyticsPanel: React.FC<AnalyticsPanelProps> = ({ analytics }) => {
  if (!analytics) {
    return (
      <section className="card">
        <div className="card-head">
          <div className="card-title">
            <BarChart3 size={15} />
            Civic Action & Safety Analytics
          </div>
        </div>
        <div className="card-body" style={{ color: 'var(--ink-muted)', fontSize: 13 }}>
          Loading offline analytics store…
        </div>
      </section>
    );
  }

  const maxTypeCount = Math.max(1, ...Object.values(analytics.by_type));
  const scoreColor =
    analytics.trip_safety_score >= 75
      ? '#059669'
      : analytics.trip_safety_score >= 55
        ? '#f59e0b'
        : '#dc2626';

  return (
    <section className="card">
      <div className="card-head">
        <div className="card-title">
          <BarChart3 size={15} />
          Civic Action & Safety Analytics
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <a
            href={municipalReportJsonUrl()}
            download="sentinel-vru-municipal-report.json"
            className="btn btn-sm"
          >
            <FileJson size={13} />
            Export JSON
          </a>
          <a
            href={municipalReportPdfUrl()}
            download="sentinel-vru-municipal-report.pdf"
            className="btn btn-sm btn-primary"
          >
            <FileText size={13} />
            <Download size={12} />
            Municipal PDF
          </a>
        </div>
      </div>

      <div className="card-body">
        <div className="kpi-grid" style={{ marginTop: 0 }}>
          <div className="kpi-box">
            <span className="kpi-label">Trip Safety Score</span>
            <span className="kpi-val mono" style={{ color: scoreColor }}>
              {analytics.trip_safety_score}
              <span style={{ fontSize: 13, color: 'var(--ink-muted)' }}>/100</span>
            </span>
            <span className="kpi-sub">
              <ShieldCheck size={11} style={{ display: 'inline', marginRight: 3 }} />
              Lower risk = higher
            </span>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Hazards Avoided</span>
            <span className="kpi-val mono" style={{ color: 'var(--emerald)' }}>
              {analytics.hazards_avoided_estimate}
            </span>
            <span className="kpi-sub">Timely early warnings</span>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Critical / High</span>
            <span className="kpi-val mono" style={{ color: 'var(--crimson)' }}>
              {analytics.critical_count + analytics.high_count}
            </span>
            <span className="kpi-sub">
              {analytics.critical_count} crit • {analytics.high_count} high
            </span>
          </div>

          <div className="kpi-box">
            <span className="kpi-label">Avg Risk Index</span>
            <span className="kpi-val mono">{analytics.avg_risk_score.toFixed(1)}</span>
            <span className="kpi-sub">{analytics.total_hazards} total logged</span>
          </div>
        </div>

        <div style={{ marginTop: 14 }}>
          <div
            style={{
              fontSize: 11,
              fontWeight: 800,
              textTransform: 'uppercase',
              letterSpacing: '0.04em',
              color: 'var(--ink-muted)',
              marginBottom: 8,
            }}
          >
            Hazard Distribution by Class
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {Object.entries(analytics.by_type)
              .sort((a, b) => b[1] - a[1])
              .map(([k, v]) => {
                const info = TYPE_LABELS[k] || { label: k, color: '#f59e0b' };
                const pct = Math.max(4, Math.round((v / maxTypeCount) * 100));
                return (
                  <div key={k} className="bar-row">
                    <span style={{ fontWeight: 700, fontSize: 11.5 }}>{info.label}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${pct}%`, background: info.color }} />
                    </div>
                    <span className="mono" style={{ textAlign: 'right', fontWeight: 800 }}>
                      {v}
                    </span>
                  </div>
                );
              })}
          </div>
        </div>

        {analytics.top_corridors.length > 0 && (
          <div style={{ marginTop: 14 }}>
            <div
              style={{
                fontSize: 11,
                fontWeight: 800,
                textTransform: 'uppercase',
                letterSpacing: '0.04em',
                color: 'var(--ink-muted)',
                marginBottom: 6,
              }}
            >
              Priority Blackspot Corridors (For Road Authorities)
            </div>
            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Corridor</th>
                    <th style={{ textAlign: 'center' }}>Events</th>
                    <th style={{ textAlign: 'center' }}>Crit</th>
                    <th style={{ textAlign: 'right' }}>Avg Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.top_corridors.slice(0, 4).map((c) => (
                    <tr key={c.corridor}>
                      <td style={{ fontWeight: 700 }}>{c.corridor}</td>
                      <td className="mono" style={{ textAlign: 'center' }}>
                        {c.hazards}
                      </td>
                      <td className="mono" style={{ textAlign: 'center', color: 'var(--crimson)', fontWeight: 800 }}>
                        {c.critical}
                      </td>
                      <td className="mono" style={{ textAlign: 'right', fontWeight: 800 }}>
                        {c.avg_risk}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
