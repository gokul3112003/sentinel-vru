import React from 'react';
import {
  Bike,
  PersonStanding,
  Volume2,
  VolumeX,
  Sun,
  Moon,
  WifiOff,
  Wifi,
  ShieldAlert,
  RefreshCw,
} from 'lucide-react';
import type { OperatingMode, ThemeMode } from '../types';

interface TopBarProps {
  mode: OperatingMode;
  onModeChange: (m: OperatingMode) => void;
  audioEnabled: boolean;
  onToggleAudio: () => void;
  onTestAudio: () => void;
  theme: ThemeMode;
  onToggleTheme: () => void;
  backendOnline: boolean;
  unsyncedCount: number;
  onSync: () => void;
  syncing: boolean;
}

export const TopBar: React.FC<TopBarProps> = ({
  mode,
  onModeChange,
  audioEnabled,
  onToggleAudio,
  onTestAudio,
  theme,
  onToggleTheme,
  backendOnline,
  unsyncedCount,
  onSync,
  syncing,
}) => {
  return (
    <header className="topbar">
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">
          <ShieldAlert size={20} strokeWidth={2.5} />
        </div>
        <div>
          <div className="brand-title">SENTINEL-VRU</div>
          <div className="brand-sub">Vulnerable Road User Shield • IITM 2027</div>
        </div>
      </div>

      <nav className="mode-switch" aria-label="Operating safety mode">
        <button
          type="button"
          className={`mode-btn ${mode === 'two_wheeler' ? 'active' : ''}`}
          onClick={() => onModeChange('two_wheeler')}
        >
          <Bike size={15} />
          Two-Wheeler Rider
        </button>
        <button
          type="button"
          className={`mode-btn ${mode === 'pedestrian' ? 'active ped' : ''}`}
          onClick={() => onModeChange('pedestrian')}
        >
          <PersonStanding size={15} />
          Pedestrian Safe-Walk
        </button>
      </nav>

      <div className="topbar-controls">
        <span className={`chip ${backendOnline ? 'ok' : 'warn'}`}>
          {backendOnline ? <Wifi size={12} /> : <WifiOff size={12} />}
          {backendOnline ? 'Edge API Online' : 'Offline Cache'}
        </span>

        <button
          type="button"
          className="btn btn-sm"
          onClick={onSync}
          disabled={!backendOnline || syncing}
          title="Mark locally queued hazards as synced to civic server"
        >
          <RefreshCw size={13} />
          {syncing ? 'Syncing…' : `Queue: ${unsyncedCount}`}
        </button>

        <button
          type="button"
          className={`btn btn-sm ${audioEnabled ? 'btn-primary' : ''}`}
          onClick={onToggleAudio}
          title="Toggle hands-free spoken warnings"
        >
          {audioEnabled ? <Volume2 size={14} /> : <VolumeX size={14} />}
          {audioEnabled ? 'Voice ON' : 'Voice OFF'}
        </button>

        <button
          type="button"
          className="btn btn-sm"
          onClick={onTestAudio}
          title="Play sample spoken alert"
        >
          Test Voice
        </button>

        <button
          type="button"
          className="btn btn-sm"
          onClick={onToggleTheme}
          title="Switch between Night Signage and Sunlight High-Contrast Mode"
        >
          {theme === 'night' ? <Sun size={14} /> : <Moon size={14} />}
          {theme === 'night' ? 'Sunlight' : 'Night'}
        </button>
      </div>
    </header>
  );
};
