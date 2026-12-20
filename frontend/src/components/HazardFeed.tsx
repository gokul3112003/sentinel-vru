import React, { useState } from 'react';
import { ListFilter, MapPin, Trash2 } from 'lucide-react';
import type { HazardLogRecord } from '../types';

interface HazardFeedProps {
  hazards: HazardLogRecord[];
  onFocusHazard: (h: HazardLogRecord) => void;
  onClearLive: () => void;
}

export const HazardFeed: React.FC<HazardFeedProps> = ({ hazards, onFocusHazard, onClearLive }) => {
  const [filter, setFilter] = useState<'all' | 'critical' | 'high' | 'unsynced'>('all');

  const filtered = hazards.filter((h) => {
    if (filter === 'critical') return h.severity === 'critical';
    if (filter === 'high') return h.severity === 'high';
    if (filter === 'unsynced') return !h.synced;
    return true;
  });

  const formatTime = (iso: string) => {
    try {
      const d = new Date(iso);
      return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
      return '--:--';
    }
  };

  return (
    <section className="card">
      <div className="card-head">
        <div className="card-title">
          <ListFilter size={15} />
          Logged Hazard Feed ({filtered.length})
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <div className="tabs">
            {(['all', 'critical', 'high', 'unsynced'] as const).map((f) => (
              <button
                key={f}
                type="button"
                className={`tab-btn ${filter === f ? 'active' : ''}`}
                onClick={() => setFilter(f)}
              >
                {f}
              </button>
            ))}
          </div>
          <button
            type="button"
            className="btn btn-sm"
            onClick={onClearLive}
            title="Clear session-logged hazards (keeps baseline Chennai seed data)"
          >
            <Trash2 size={12} />
            Reset Live
          </button>
        </div>
      </div>

      <div className="card-body">
        <div className="feed-list">
          {filtered.length === 0 ? (
            <div style={{ padding: 14, color: 'var(--ink-muted)', fontSize: 12.5 }}>
              No hazards match this filter. Start a sample clip or webcam stream to detect live hazards.
            </div>
          ) : (
            filtered.slice(0, 40).map((h) => (
              <div
                key={h.id}
                className={`feed-item ${h.severity}`}
                onClick={() => onFocusHazard(h)}
                style={{ cursor: 'pointer' }}
                title="Click to locate on crowd hazard map"
              >
                <span className={`severity-tag ${h.severity}`}>{h.severity}</span>
                <div style={{ minWidth: 0 }}>
                  <div className="feed-title">
                    {h.label}{' '}
                    {!h.synced && (
                      <span
                        className="mono"
                        style={{
                          fontSize: 10,
                          color: 'var(--amber)',
                          marginLeft: 6,
                          fontWeight: 700,
                        }}
                      >
                        LOCAL
                      </span>
                    )}
                  </div>
                  <div className="feed-meta mono">
                    <MapPin size={10} style={{ display: 'inline', marginRight: 3 }} />
                    {h.lat.toFixed(4)}, {h.lng.toFixed(4)} • {h.distance_m.toFixed(1)}m
                    {h.ttc_sec !== null ? ` • TTC ${h.ttc_sec.toFixed(1)}s` : ''} • {formatTime(h.timestamp)}
                  </div>
                  <div className="feed-meta" style={{ marginTop: 1 }}>
                    {h.corridor}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div className="mono" style={{ fontSize: 15, fontWeight: 900 }}>
                    {h.risk_score}
                  </div>
                  <div style={{ fontSize: 9.5, color: 'var(--ink-dim)', textTransform: 'uppercase' }}>
                    Risk
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </section>
  );
};
