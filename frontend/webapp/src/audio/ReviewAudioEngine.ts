import type { TrackSide } from '../types/review';

export const SWITCH_RAMP_SEC = 0.005;

export class ReviewAudioEngine {
  private ctx: AudioContext | null = null;
  private rawBuf: AudioBuffer | null = null;
  private procBuf: AudioBuffer | null = null;
  private srcRaw: AudioBufferSourceNode | null = null;
  private srcProc: AudioBufferSourceNode | null = null;
  private gainRaw: GainNode | null = null;
  private gainProc: GainNode | null = null;
  private masterGain: GainNode | null = null;
  private playing = false;
  private loop = false;
  private activeSide: TrackSide = 'A';
  private volume = 0.9;
  private offsetSec = 0;
  private startedAtCtxSec = 0;
  private onEnded: (() => void) | null = null;

  constructor(onEnded?: () => void) {
    this.onEnded = onEnded ?? null;
  }

  public async loadBuffers(rawBytes: ArrayBuffer, procBytes: ArrayBuffer): Promise<{ raw: AudioBuffer; proc: AudioBuffer }> {
    this.stop();
    if (!this.ctx || this.ctx.state === 'closed') {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      this.ctx = new Ctx();
    }
    this.rawBuf = await this.ctx.decodeAudioData(rawBytes);
    this.procBuf = await this.ctx.decodeAudioData(procBytes);
    this.offsetSec = 0;
    return { raw: this.rawBuf, proc: this.procBuf };
  }

  public getDurationSec(): number {
    if (!this.rawBuf && !this.procBuf) return 0;
    return Math.max(this.rawBuf?.duration ?? 0, this.procBuf?.duration ?? 0);
  }

  public getCurrentTimeSec(): number {
    if (!this.playing || !this.ctx) return this.offsetSec;
    const dur = this.getDurationSec();
    const elapsed = this.ctx.currentTime - this.startedAtCtxSec;
    const pos = this.offsetSec + Math.max(0, elapsed);
    return dur > 0 ? (this.loop ? pos % dur : Math.min(dur, pos)) : 0;
  }

  public isPlaying(): boolean {
    return this.playing;
  }

  public setLoop(enabled: boolean): void {
    this.loop = enabled;
    if (this.srcRaw) this.srcRaw.loop = enabled;
    if (this.srcProc) this.srcProc.loop = enabled;
  }

  public setVolume(val: number): void {
    this.volume = Math.max(0, Math.min(1.5, val));
    if (this.masterGain && this.ctx) {
      this.masterGain.gain.setTargetAtTime(this.volume, this.ctx.currentTime, 0.01);
    }
  }

  public setSide(side: TrackSide): void {
    this.activeSide = side;
    if (!this.ctx || !this.gainRaw || !this.gainProc) return;
    const t = this.ctx.currentTime;
    this.gainRaw.gain.cancelScheduledValues(t);
    this.gainProc.gain.cancelScheduledValues(t);
    this.gainRaw.gain.setValueAtTime(this.gainRaw.gain.value, t);
    this.gainProc.gain.setValueAtTime(this.gainProc.gain.value, t);
    this.gainRaw.gain.linearRampToValueAtTime(side === 'A' ? 1 : 0, t + SWITCH_RAMP_SEC);
    this.gainProc.gain.linearRampToValueAtTime(side === 'B' ? 1 : 0, t + SWITCH_RAMP_SEC);
  }

  public async play(fromSec?: number): Promise<void> {
    if (!this.rawBuf || !this.procBuf) return;
    if (!this.ctx || this.ctx.state === 'closed') return;
    if (this.ctx.state === 'suspended') await this.ctx.resume();
    this.stopSourcesOnly();
    const dur = this.getDurationSec();
    this.offsetSec = fromSec !== undefined ? Math.max(0, Math.min(dur, fromSec)) : this.offsetSec;
    if (this.offsetSec >= dur) this.offsetSec = 0;

    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.value = this.volume;
    this.masterGain.connect(this.ctx.destination);

    this.gainRaw = this.ctx.createGain();
    this.gainProc = this.ctx.createGain();
    this.gainRaw.gain.value = this.activeSide === 'A' ? 1 : 0;
    this.gainProc.gain.value = this.activeSide === 'B' ? 1 : 0;
    this.gainRaw.connect(this.masterGain);
    this.gainProc.connect(this.masterGain);

    this.srcRaw = this.ctx.createBufferSource();
    this.srcProc = this.ctx.createBufferSource();
    this.srcRaw.buffer = this.rawBuf;
    this.srcProc.buffer = this.procBuf;
    this.srcRaw.loop = this.loop;
    this.srcProc.loop = this.loop;
    this.srcRaw.connect(this.gainRaw);
    this.srcProc.connect(this.gainProc);

    this.startedAtCtxSec = this.ctx.currentTime;
    this.playing = true;
    this.srcRaw.onended = () => {
      if (this.playing && !this.loop) {
        this.playing = false;
        this.offsetSec = 0;
        this.onEnded?.();
      }
    };
    this.srcRaw.start(0, this.offsetSec);
    this.srcProc.start(0, this.offsetSec);
  }

  public pause(): void {
    if (!this.playing) return;
    this.offsetSec = this.getCurrentTimeSec();
    this.playing = false;
    this.stopSourcesOnly();
  }

  public stop(): void {
    this.playing = false;
    this.offsetSec = 0;
    this.stopSourcesOnly();
  }

  private stopSourcesOnly(): void {
    for (const s of [this.srcRaw, this.srcProc]) {
      if (s) {
        s.onended = null;
        try { s.stop(); } catch { /* noop */ }
        s.disconnect();
      }
    }
    this.srcRaw = null;
    this.srcProc = null;
  }
}
