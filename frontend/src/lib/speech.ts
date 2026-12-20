/**
 * Hands-Free Web Speech API TTS Co-Pilot for Sentinel-VRU.
 * Enforces cooldown gating and interrupts lower-priority alerts when a critical hazard triggers.
 */
class VoiceAlertEngine {
  private lastSpokenText = '';
  private lastSpokenAt = 0;
  private enabled = true;

  public setEnabled(on: boolean) {
    this.enabled = on;
    if (!on && typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }

  public isSupported(): boolean {
    return typeof window !== 'undefined' && 'speechSynthesis' in window;
  }

  public speak(text: string, priority: 'none' | 'warn' | 'critical'): boolean {
    if (!this.enabled || priority === 'none' || !text) return false;
    const now = performance.now();
    const cooldownMs = priority === 'critical' ? 2800 : 4500;

    if (text === this.lastSpokenText && now - this.lastSpokenAt < cooldownMs) {
      return false;
    }
    if (now - this.lastSpokenAt < (priority === 'critical' ? 1400 : 2800)) {
      return false;
    }

    this.lastSpokenText = text;
    this.lastSpokenAt = now;

    if (!this.isSupported()) return false;
    try {
      const synth = window.speechSynthesis;
      if (priority === 'critical') {
        synth.cancel();
      } else if (synth.speaking) {
        return false;
      }
      const utter = new SpeechSynthesisUtterance(text);
      utter.rate = priority === 'critical' ? 1.15 : 1.02;
      utter.pitch = priority === 'critical' ? 1.08 : 1.0;
      utter.volume = 1.0;
      // Prefer Indian English voice if installed on device
      const voices = synth.getVoices();
      const preferred =
        voices.find((v) => /en[-_]IN/i.test(v.lang)) ||
        voices.find((v) => /^en/i.test(v.lang));
      if (preferred) utter.voice = preferred;
      synth.speak(utter);
      return true;
    } catch {
      return false;
    }
  }

  public announceTest(mode: 'two_wheeler' | 'pedestrian') {
    const msg =
      mode === 'two_wheeler'
        ? 'Sentinel VRU armed. Two-wheeler rider shield active.'
        : 'Sentinel VRU armed. Pedestrian safe-walk alerts active.';
    this.lastSpokenAt = 0;
    this.speak(msg, 'critical');
  }
}

export const voiceEngine = new VoiceAlertEngine();
