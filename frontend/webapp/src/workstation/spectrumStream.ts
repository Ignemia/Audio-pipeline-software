// Live spectrum stream (M-15): one EventSource outside the components, since the equalizer panel is
// rebuilt on every preset change. No application state is read here; see spectrumFeed.ts.
import { SPECTRUM_SILENCE_DB } from './spectrumLayer.ts';

export const SPECTRUM_STREAM_URL = '/api/spectrum/stream';
export const SPECTRUM_EVENT_NAME = 'spectrum';
export const SPECTRUM_RETRY_MS = 5000;
export const SPECTRUM_STALE_MS = 500;
export const SPECTRUM_PACKET_VERSION = 1; // SpectrumStreamConstants.PACKET_VERSION of the backend
// Without messages the picture goes on as the backend would: its picture rate and its fall speed.
export const SPECTRUM_RATE_HZ = 30;
export const SPECTRUM_FALL_DB_PER_S = 35;
export const SPECTRUM_FALL_STEP_MS = Math.round(1000 / SPECTRUM_RATE_HZ);
export const SPECTRUM_FALL_STEP_DB = SPECTRUM_FALL_DB_PER_S / SPECTRUM_RATE_HZ;
const SOURCE_CLOSED = 2; // EventSource.CLOSED: the browser will not retry by itself

/** One measurement of the spectrum. */
export interface SpectrumFrame {
  seq: number;
  active: boolean;
  freqs: number[];
  before: number[];
  after: number[];
}

/** What has to hold for the spectrum to be streamed. */
export interface SpectrumConditions {
  eqPopupOpen: boolean;
  showSpectrum: boolean;
  online: boolean;
  hidden: boolean;
}

/** The part of an event stream that is used here. */
export interface SpectrumSource {
  readonly readyState: number;
  onopen: ((ev: Event) => unknown) | null;
  onerror: ((ev: Event) => unknown) | null;
  addEventListener(type: string, listener: (ev: Event) => void): void;
  close(): void;
}

/** Stream and timers, given from outside. */
export interface SpectrumStreamDeps {
  openSource(url: string): SpectrumSource | null;
  setTimer(run: () => void, delayMs: number): number;
  clearTimer(id: number): void;
}

/** Gets every picture, and whether the connection is refused or lost. */
export type SpectrumListener = (frame: SpectrumFrame | null, failed: boolean) => void;

/** True for a list of finite numbers only. */
const isNumberList = (value: unknown): value is number[] => Array.isArray(value) && value.every((item) => Number.isFinite(item));

/** A message of the known version with lists of one length, or null. */
export function parseSpectrumMessage(raw: string): SpectrumFrame | null {
  try {
    const data = JSON.parse(raw) as Record<string, unknown> | null;
    if (!data || data.v !== SPECTRUM_PACKET_VERSION || typeof data.seq !== 'number' || typeof data.active !== 'boolean') return null;
    const { freqs_hz: freqs, before_db: before, after_db: after } = data;
    if (!isNumberList(freqs) || !isNumberList(before) || !isNumberList(after)) return null;
    if (before.length !== freqs.length || after.length !== freqs.length || freqs.some((hz) => hz <= 0)) return null;
    return { seq: data.seq, active: data.active, freqs, before, after };
  } catch {
    return null;
  }
}

/** Open only while somebody can see the picture and the application answers. */
export function wantsSpectrumStream(now: SpectrumConditions): boolean {
  return now.eqPopupOpen && now.showSpectrum && now.online && !now.hidden;
}

/** True when the backend says that no audio reaches the equalizer; unknown without a frame. */
export function isWithoutAudio(frame: SpectrumFrame | null): boolean {
  return frame !== null && !frame.active;
}

/** The frame one fall step lower, or null once nothing is left to see. */
export function fallFrame(frame: SpectrumFrame, stepDb: number): SpectrumFrame | null {
  /** One fall step down. */
  const lower = (db: number): number => db - stepDb;
  const next = { ...frame, before: frame.before.map(lower), after: frame.after.map(lower) };
  /** Loud enough to be drawn. */
  const visible = (db: number): boolean => db > SPECTRUM_SILENCE_DB;
  return next.before.some(visible) || next.after.some(visible) ? next : null;
}

/** Keeps one connection open while wanted and hands every picture to its listeners. */
export class SpectrumStream {
  private readonly deps: SpectrumStreamDeps;
  private readonly listeners = new Set<SpectrumListener>();
  private source: SpectrumSource | null = null;
  private frame: SpectrumFrame | null = null;
  private wanted = false;
  private failed = false;
  private staleTimer: number | null = null;
  private retryTimer: number | null = null;

  /** The connection and the timers come from outside, so that tests can replace them. */
  public constructor(deps: SpectrumStreamDeps) {
    this.deps = deps;
  }

  /** The listener gets the latest frame at once, so a rebuilt panel does not start empty. */
  public subscribe(listener: SpectrumListener): () => void {
    this.listeners.add(listener);
    listener(this.frame, this.failed);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /** Open or close the connection; false when nothing changed or it could not be opened. */
  public setWanted(wanted: boolean): boolean {
    if (wanted === this.wanted) return false;
    this.wanted = wanted;
    if (wanted) return this.open();
    this.close();
    this.stopTimers();
    this.failed = false;
    return this.publish(null);
  }

  /** Remember a picture and hand it out. */
  private publish(frame: SpectrumFrame | null): boolean {
    this.frame = frame;
    this.listeners.forEach((listener) => listener(frame, this.failed));
    return true;
  }

  /** Tell the listeners when the connection breaks or works again. */
  private setFailed(failed: boolean): boolean {
    if (failed === this.failed) return false;
    this.failed = failed;
    return this.publish(this.frame);
  }

  /** Connect; a refused connection is tried again after SPECTRUM_RETRY_MS. */
  private open(): boolean {
    const source = this.deps.openSource(SPECTRUM_STREAM_URL);
    if (!source) {
      this.setFailed(true);
      return false;
    }
    this.source = source;
    source.onopen = () => {
      if (source === this.source) this.setFailed(false);
    };
    source.addEventListener(SPECTRUM_EVENT_NAME, (ev: Event) => {
      const frame = source === this.source ? parseSpectrumMessage((ev as MessageEvent<string>).data) : null;
      if (!frame) return;
      this.failed = false;
      this.publish(frame);
      this.armStale(SPECTRUM_STALE_MS);
    });
    source.onerror = () => {
      if (source !== this.source) return;
      this.setFailed(true);
      // Anything but CLOSED is retried by the browser; the stale timer empties the picture meanwhile.
      if (source.readyState !== SOURCE_CLOSED) return;
      this.close();
      this.retryTimer = this.deps.setTimer(() => {
        this.retryTimer = null;
        if (this.wanted) this.open();
      }, SPECTRUM_RETRY_MS);
    };
    return true;
  }

  /** Without messages the picture falls to nothing instead of freezing (RTA-R10). */
  private armStale(delayMs: number): void {
    if (this.staleTimer !== null) this.deps.clearTimer(this.staleTimer);
    this.staleTimer = this.deps.setTimer(() => {
      this.staleTimer = null;
      if (!this.frame) return;
      const lower = fallFrame(this.frame, SPECTRUM_FALL_STEP_DB);
      this.publish(lower);
      if (lower) this.armStale(SPECTRUM_FALL_STEP_MS);
    }, delayMs);
  }

  /** Drop the connection; late messages of it are ignored. */
  private close(): void {
    this.source?.close();
    this.source = null;
  }

  /** Forget the waiting fall step and the waiting retry. */
  private stopTimers(): void {
    if (this.staleTimer !== null) this.deps.clearTimer(this.staleTimer);
    if (this.retryTimer !== null) this.deps.clearTimer(this.retryTimer);
    this.staleTimer = null;
    this.retryTimer = null;
  }
}
