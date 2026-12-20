import React, { useCallback, useEffect, useState } from 'react';
import { TopBar } from './components/TopBar';
import { VisionHUD } from './components/VisionHUD';
import { HazardMap } from './components/HazardMap';
import { AnalyticsPanel } from './components/AnalyticsPanel';
import { HazardFeed } from './components/HazardFeed';
import {
  clearLiveHazards,
  fetchAnalytics,
  fetchGpsTraces,
  fetchHazards,
  fetchHealth,
  fetchSampleVideos,
  syncHazards,
} from './lib/api';
import { cacheHazardsOffline, readCachedHazards } from './lib/offlineStore';
import { voiceEngine } from './lib/speech';
import type {
  AnalyticsSummary,
  GPSPoint,
  HazardLogRecord,
  OperatingMode,
  SampleVideoInfo,
  ThemeMode,
} from './types';

export default function App() {
  const [mode, setMode] = useState<OperatingMode>('two_wheeler');
  const [theme, setTheme] = useState<ThemeMode>('night');
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [backendOnline, setBackendOnline] = useState(true);
  const [syncing, setSyncing] = useState(false);

  const [samples, setSamples] = useState<SampleVideoInfo[]>([]);
  const [traces, setTraces] = useState<Record<string, GPSPoint[]>>({});
  const [hazards, setHazards] = useState<HazardLogRecord[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [liveGps, setLiveGps] = useState<GPSPoint | null>(null);
  const [focusedHazard, setFocusedHazard] = useState<HazardLogRecord | null>(null);
  const [engineLabel, setEngineLabel] = useState('OpenCV-Edge Hybrid');
  const [deviceLabel, setDeviceLabel] = useState('cpu');

  // Apply theme attribute to document
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  useEffect(() => {
    voiceEngine.setEnabled(audioEnabled);
  }, [audioEnabled]);

  const refreshData = useCallback(async () => {
    try {
      const [hz, an] = await Promise.all([fetchHazards({ limit: 250 }), fetchAnalytics()]);
      setHazards(hz);
      setAnalytics(an);
      setBackendOnline(true);
      await cacheHazardsOffline(hz);
    } catch {
      setBackendOnline(false);
      const cached = await readCachedHazards();
      if (cached.length > 0) setHazards(cached);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [h, sv, tr] = await Promise.all([fetchHealth(), fetchSampleVideos(), fetchGpsTraces()]);
        setEngineLabel(h.engine.engine);
        setDeviceLabel(h.engine.device);
        setSamples(sv);
        setTraces(tr);
        setBackendOnline(true);
      } catch {
        setBackendOnline(false);
      }
      await refreshData();
    })();
  }, [refreshData]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await syncHazards();
      await refreshData();
    } finally {
      setSyncing(false);
    }
  };

  const handleClearLive = async () => {
    try {
      await clearLiveHazards();
      await refreshData();
    } catch {
      // ignore
    }
  };

  const unsyncedCount = hazards.filter((h) => !h.synced).length;

  return (
    <div className="app-shell">
      <TopBar
        mode={mode}
        onModeChange={setMode}
        audioEnabled={audioEnabled}
        onToggleAudio={() => setAudioEnabled((v) => !v)}
        onTestAudio={() => voiceEngine.announceTest(mode)}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === 'night' ? 'sunlight' : 'night'))}
        backendOnline={backendOnline}
        unsyncedCount={unsyncedCount}
        onSync={handleSync}
        syncing={syncing}
      />

      <main className="workspace">
        <div className="col-stack">
          <VisionHUD
            mode={mode}
            samples={samples}
            engineLabel={engineLabel}
            deviceLabel={deviceLabel}
            onHazardLogged={refreshData}
            onLiveGps={setLiveGps}
          />
          <AnalyticsPanel analytics={analytics} />
        </div>

        <div className="col-stack">
          <HazardMap
            hazards={hazards}
            traces={traces}
            liveGps={liveGps}
            focusedHazard={focusedHazard}
            theme={theme}
          />
          <HazardFeed
            hazards={hazards}
            onFocusHazard={(h) => setFocusedHazard(h)}
            onClearLive={handleClearLive}
          />
        </div>
      </main>
    </div>
  );
}
