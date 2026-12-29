// Echo test sound of the echo canceller.
// Plays a 120 ms alignment chirp followed by a speech-cadence band-limited noise burst so the
// AEC node has a speaker reference to converge on. Pauses and resumes browser monitoring around it.
import { APP_SAMPLE_RATE } from '../constants/audioConstants.ts';
import type { PausableMonitor } from '../workstation/speakerShare';
import { openAudioContext, resumeAudioContext } from './openAudioContext.ts';

/** The monitor the echo test plays beside; it is told when the test starts and ends. */
export interface AecBurstMonitorHost extends PausableMonitor {
  onBurstStateChange(playing: boolean): void;
}

/** Plays a short sound through the speakers, so that the echo canceller has an echo to remove. */
export class AecEchoTestBurstPlayer {
  static DURATION_SEC = 2.5;
  static CHIRP_SEC = 0.12;
  static CHIRP_START_HZ = 600;
  static CHIRP_SWEEP_HZ = 1200;
  static SIGNAL_LEVEL = 0.28;
  static CADENCE_FLOOR = 0.45;
  static CADENCE_DEPTH = 0.55;
  static CADENCE_HZ = 3.2;
  static FADE_OUT_SEC = 0.04;
  static HIGHPASS_HZ = 300;
  static LOWPASS_HZ = 3400;
  static OUTPUT_GAIN = 0.85;
  static STOP_MARGIN_SEC = 0.1;

  private audioCtx: AudioContext | null = null;
  private active = false; // from the click on, also while the monitor is still being paused
  private playCount = 0;
  private stopTimerId: number | null = null;
  private resumeMonitorAfter = false;
  private sources: AudioBufferSourceNode[] = [];
  private queue: Promise<unknown> = Promise.resolve(); // starts and stops run one after another

  private readonly host: AecBurstMonitorHost;

  /** Takes the monitor that waits while the test plays. */
  constructor(host: AecBurstMonitorHost) {
    this.host = host;
  }

  /** True while the test sound plays or is about to. */
  public isPlaying(): boolean {
    return this.active;
  }

  /** Start the test sound, or stop the one that plays; true when it plays now. */
  public async toggle(): Promise<boolean> {
    if (this.active) {
      await this.stop();
      return false;
    }
    return this.play();
  }

  /** Play the test sound, with the monitor waiting; false when this browser cannot make a sound. */
  public async play(): Promise<boolean> {
    if (this.active) return true;
    this.active = true;
    this.playCount += 1;
    const playId = this.playCount;
    return this.enqueue(async () => {
      try {
        if (await this.startSound(() => this.active && playId === this.playCount)) return true;
      } catch {
        /* no sound: the stop below puts everything back */
      }
      if (this.active && playId === this.playCount) void this.stop();
      return false;
    });
  }

  /** Run one start or stop after those before it. */
  private enqueue(step: () => Promise<boolean>): Promise<boolean> {
    const next = this.queue.then(step);
    this.queue = next.catch(() => false);
    return next;
  }

  /** Pause the monitor and start the sound; false when it was stopped meanwhile or cannot be played. */
  private async startSound(isWanted: () => boolean): Promise<boolean> {
    if (!isWanted()) return false;
    if (!this.audioCtx) this.audioCtx = openAudioContext();
    const audioCtx = this.audioCtx;
    if (!audioCtx) return false;
    if (this.host.isMonitorPlaying()) {
      this.resumeMonitorAfter = true;
      await this.host.pauseMonitor();
    }
    await resumeAudioContext(audioCtx);
    if (!isWanted()) return false;
    const sampleRate = audioCtx.sampleRate || APP_SAMPLE_RATE;
    const samples = AecEchoTestBurstPlayer.renderBurst(sampleRate);
    const buffer = audioCtx.createBuffer(1, samples.length, sampleRate);
    buffer.getChannelData(0).set(samples);
    const src = this.connectThroughBand(audioCtx, buffer);
    this.sources = [src];
    this.host.onBurstStateChange(true);
    src.onended = () => {
      if (this.active) void this.stop();
    };
    src.start();
    this.stopTimerId = window.setTimeout(() => {
      void this.stop();
    }, Math.round((AecEchoTestBurstPlayer.DURATION_SEC + AecEchoTestBurstPlayer.STOP_MARGIN_SEC) * 1000));
    return true;
  }

  /** The samples of the test sound at this rate: the chirp, then the noise in the rhythm of speech. */
  public static renderBurst(sampleRate: number): Float32Array {
    const totalSamples = Math.floor(sampleRate * AecEchoTestBurstPlayer.DURATION_SEC);
    const samples = new Float32Array(totalSamples);
    const chirpSamples = Math.floor(AecEchoTestBurstPlayer.CHIRP_SEC * sampleRate);
    for (let i = 0; i < totalSamples; i++) {
      const timeSec = i / sampleRate;
      if (i < chirpSamples) {
        const frac = i / Math.max(1, chirpSamples);
        const freq = AecEchoTestBurstPlayer.CHIRP_START_HZ + AecEchoTestBurstPlayer.CHIRP_SWEEP_HZ * frac;
        const env = Math.sin(Math.PI * frac);
        samples[i] = AecEchoTestBurstPlayer.SIGNAL_LEVEL * env * Math.sin(2 * Math.PI * freq * timeSec);
      } else {
        const cadence = AecEchoTestBurstPlayer.CADENCE_FLOOR
          + AecEchoTestBurstPlayer.CADENCE_DEPTH * Math.max(0, Math.sin(2 * Math.PI * AecEchoTestBurstPlayer.CADENCE_HZ * timeSec));
        const edge = Math.min(1.0, (totalSamples - i) / (AecEchoTestBurstPlayer.FADE_OUT_SEC * sampleRate));
        samples[i] = (Math.random() * 2 - 1) * AecEchoTestBurstPlayer.SIGNAL_LEVEL * cadence * edge;
      }
    }
    return samples;
  }

  /** A source for the sound, limited to the speech band and connected to the speakers. */
  private connectThroughBand(audioCtx: AudioContext, buffer: AudioBuffer): AudioBufferSourceNode {
    const src = audioCtx.createBufferSource();
    src.buffer = buffer;
    const highPass = audioCtx.createBiquadFilter();
    highPass.type = 'highpass';
    highPass.frequency.value = AecEchoTestBurstPlayer.HIGHPASS_HZ;
    const lowPass = audioCtx.createBiquadFilter();
    lowPass.type = 'lowpass';
    lowPass.frequency.value = AecEchoTestBurstPlayer.LOWPASS_HZ;
    const gain = audioCtx.createGain();
    gain.gain.value = AecEchoTestBurstPlayer.OUTPUT_GAIN;
    src.connect(highPass);
    highPass.connect(lowPass);
    lowPass.connect(gain);
    gain.connect(audioCtx.destination);
    return src;
  }

  /** Stop the test sound, give the sound device back and let the monitor go on. */
  public async stop(): Promise<boolean> {
    if (this.stopTimerId) {
      window.clearTimeout(this.stopTimerId);
      this.stopTimerId = null;
    }
    this.active = false;
    for (const source of this.sources) {
      try {
        source.onended = null;
        source.stop();
      } catch {
        /* ignore */
      }
    }
    this.sources = [];
    this.host.onBurstStateChange(false);
    return this.enqueue(() => this.release());
  }

  /** Close the audio context and resume a paused monitor, unless the next test sound already waits. */
  private async release(): Promise<boolean> {
    if (this.active) return true;
    const audioCtx = this.audioCtx;
    this.audioCtx = null;
    if (audioCtx) await audioCtx.close();
    const shouldResume = this.resumeMonitorAfter;
    this.resumeMonitorAfter = false;
    if (shouldResume) await this.host.resumeMonitorIfAllowed();
    return true;
  }
}
