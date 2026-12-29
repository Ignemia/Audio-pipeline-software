// Live monitor playback in the browser.
// Streams float32 mono PCM from /api/audio/monitor/stream into an AudioWorklet ring buffer,
// falling back to scheduled AudioBufferSourceNodes when AudioWorklet is unavailable.
import { API_PATHS } from '../constants/apiPaths';
import {
  APP_SAMPLE_RATE,
  DEFAULT_BLOCK_SAMPLES,
  MAX_SAMPLE_RATE,
  MIN_SAMPLE_RATE,
  MONITOR_MIN_MAX_QUEUED_SAMPLES,
  MONITOR_MIN_QUEUED_SAMPLES,
  MONITOR_QUEUE_HEADROOM_SAMPLES,
  MONITOR_STARVED_FADE,
  NO_SOUND_TEXT,
} from '../constants/audioConstants';
import { openAudioContext, resumeAudioContext } from './openAudioContext';
/** Told why the monitor stream ended on its own. */
type StreamEndedHandler = (reason: string) => void;
/** Told which output could not be opened. */
type SinkFallbackHandler = (requestedId: string) => void;
/** An audio context that can be sent to a chosen output; not in the DOM types yet. */
interface SinkCapableAudioContext extends AudioContext {
  setSinkId(sinkId: string): Promise<void>;
  readonly sinkId: unknown; // string, or AudioSinkInfo for { type: 'none' }
}

/** Plays the live monitor stream of the app in this page. */
export class BrowserAudioMonitorPlayer {
  static BYTES_PER_SAMPLE = 4;
  static JITTER_CUSHION_SEC = 0.045;
  static MAX_LAG_SEC = 0.16;
  static WORKLET_NAME = 'monitor-ring-processor';
  static WORKLET_CODE = `
class MonitorRingProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.cap = 65536;
    this.mask = this.cap - 1;
    this.ring = new Float32Array(this.cap);
    this.writePos = 0;
    this.readPos = 0;
    this.primed = false;
    const initBuf = options && options.processorOptions && options.processorOptions.engineBufferSize;
    this.setBuffer(initBuf || ${DEFAULT_BLOCK_SAMPLES});
    this.lastOut = 0.0;
    this.srcRate = (options && options.processorOptions && options.processorOptions.streamSampleRate) || sampleRate;
    this.fracPhase = 0.0;
    this.port.onmessage = (ev) => {
      const msg = ev.data;
      if (!msg) return;
      if (msg.type === 'rate' && Number.isFinite(msg.sampleRate)) {
        this.srcRate = msg.sampleRate;
        return;
      }
      if (msg.type === 'bufferSize' && Number.isFinite(msg.bufferSize) && msg.bufferSize > 0) {
        this.setBuffer(Math.round(msg.bufferSize));
        return;
      }
      if (msg.type === 'reset') {
        this.ring.fill(0);
        this.writePos = 0;
        this.readPos = 0;
        this.primed = false;
        this.lastOut = 0.0;
        this.fracPhase = 0.0;
        return;
      }
      const chunk = msg instanceof Float32Array ? msg : msg.samples;
      if (!(chunk instanceof Float32Array) || chunk.length === 0) return;
      const queued = this.writePos - this.readPos;
      if (queued + chunk.length >= this.cap) {
        this.readPos = this.writePos - Math.min(this.targetQueued, queued);
      }
      for (let i = 0; i < chunk.length; i++) {
        this.ring[this.writePos & this.mask] = chunk[i];
        this.writePos++;
      }
      if (!this.primed && (this.writePos - this.readPos) >= this.primeSamples) {
        this.primed = true;
      }
      if ((this.writePos - this.readPos) > this.maxQueued) {
        this.readPos = this.writePos - this.targetQueued;
      }
    };
  }

  setBuffer(block) {
    this.primeSamples = Math.max(${MONITOR_MIN_QUEUED_SAMPLES}, block);
    this.targetQueued = this.primeSamples;
    const ceiling = block * 2 + ${MONITOR_QUEUE_HEADROOM_SAMPLES};
    this.maxQueued = Math.min(this.cap - ${MONITOR_QUEUE_HEADROOM_SAMPLES}, Math.max(${MONITOR_MIN_MAX_QUEUED_SAMPLES}, ceiling));
  }

  process(_inputs, outputs) {
    const out = outputs[0] && outputs[0][0];
    if (!out) return true;
    const avail = this.writePos - this.readPos;
    if (!this.primed || avail < 2) {
      if (this.primed && avail < 2) {
        this.primed = false;
        this.readPos = this.writePos;
      }
      for (let i = 0; i < out.length; i++) {
        this.lastOut *= ${MONITOR_STARVED_FADE};
        out[i] = this.lastOut;
      }
      return true;
    }

    const ratio = this.srcRate / sampleRate;
    if (Math.abs(ratio - 1.0) < 1e-4) {
      for (let i = 0; i < out.length; i++) {
        if (this.readPos < this.writePos) {
          const s = this.ring[this.readPos & this.mask];
          this.readPos++;
          this.lastOut = s;
          out[i] = s;
        } else {
          this.primed = false;
          this.lastOut *= ${MONITOR_STARVED_FADE};
          out[i] = this.lastOut;
        }
      }
      return true;
    }

    for (let i = 0; i < out.length; i++) {
      const idx0 = this.readPos + Math.floor(this.fracPhase);
      if (idx0 + 1 < this.writePos) {
        const alpha = this.fracPhase - Math.floor(this.fracPhase);
        const s0 = this.ring[idx0 & this.mask];
        const s1 = this.ring[(idx0 + 1) & this.mask];
        const s = s0 + (s1 - s0) * alpha;
        this.lastOut = s;
        out[i] = s;
        this.fracPhase += ratio;
        if (this.fracPhase >= 1.0) {
          const adv = Math.floor(this.fracPhase);
          this.readPos += adv;
          this.fracPhase -= adv;
        }
      } else {
        this.primed = false;
        this.readPos = this.writePos;
        this.fracPhase = 0.0;
        this.lastOut *= ${MONITOR_STARVED_FADE};
        out[i] = this.lastOut;
      }
    }
    return true;
  }
}
registerProcessor('monitor-ring-processor', MonitorRingProcessor);
`;

  private audioCtx: AudioContext | null = null;
  private workletNode: AudioWorkletNode | null = null;
  private workletReady = false;
  private workletBlobUrl: string | null = null;
  private abortController: AbortController | null = null;
  private nextPlayTime = 0;
  private active = false;
  private streamSampleRate = APP_SAMPLE_RATE;
  private engineBufferSize = DEFAULT_BLOCK_SAMPLES;
  private onStreamEnded: StreamEndedHandler | null = null;
  private sinkId = ''; // the device the user chose; kept when setSinkId fails so later contexts retry it
  private appliedSinkId = ''; // the device the open context actually plays on
  private failedSinkId = ''; // last choice reported as failed; suppresses repeat fallback toasts
  private onSinkFallback: SinkFallbackHandler | null = null;
  private sinkQueue: Promise<boolean> = Promise.resolve(true); // sink changes run one at a time

  /** Take the block size of the app; false for a number that cannot be one. */
  public setEngineBufferSize(samples: number): boolean {
    if (!Number.isFinite(samples) || samples <= 0) return false;
    this.engineBufferSize = Math.round(samples);
    if (this.workletReady && this.workletNode) {
      this.workletNode.port.postMessage({ type: 'bufferSize', bufferSize: this.engineBufferSize });
    }
    return true;
  }

  /** True between start and stop, or until the stream ends. */
  public isPlaying(): boolean {
    return this.active;
  }

  /** The id of the output in use; empty for the default. */
  public getOutputDevice(): string {
    return this.appliedSinkId;
  }

  /** Set who is told when the chosen output cannot be opened. */
  public setSinkFallbackHandler(handler: SinkFallbackHandler | null): boolean {
    this.onSinkFallback = handler;
    return true;
  }

  /** Choose the output to play on. */
  public async setOutputDevice(sinkId: string): Promise<boolean> {
    if (sinkId !== this.sinkId) this.failedSinkId = ''; // a new choice may report its own failure
    this.sinkId = sinkId;
    return this.applySinkId(); // no open context: stored, applied by the next prepareAudioContext()
  }

  /**
   * Serialized so ctx.sinkId is never stale: a pending setSinkId always finishes before the next
   * request compares against it, and the last queued request always reflects the latest choice.
   */
  private applySinkId(): Promise<boolean> {
    this.sinkQueue = this.sinkQueue.then(
      () => this.applySinkIdNow(),
      () => this.applySinkIdNow(),
    );
    return this.sinkQueue;
  }

  /** Send the context to the chosen output; the default when that fails. */
  private async applySinkIdNow(): Promise<boolean> {
    const ctx = this.audioCtx as SinkCapableAudioContext | null;
    if (!ctx || ctx.state === 'closed' || typeof ctx.setSinkId !== 'function') return true;
    const requested = this.sinkId;
    if (ctx.sinkId === requested) {
      this.appliedSinkId = requested;
      return true;
    }
    try {
      await ctx.setSinkId(requested);
      this.appliedSinkId = requested;
      if (this.sinkId === requested) this.failedSinkId = '';
      return true;
    } catch {
      if (this.sinkId !== requested) return false; // a newer choice is queued behind this one
      try {
        await ctx.setSinkId('');
        this.appliedSinkId = '';
      } catch {
        /* the context keeps its previous device */
      }
      if (this.sinkId !== requested) return false; // the user moved on while falling back: no stale toast
      if (this.failedSinkId !== requested) {
        this.failedSinkId = requested;
        if (this.onSinkFallback) this.onSinkFallback(requested);
      }
      return false;
    }
  }

  /** Make and resume the audio context and its worklet; needs a click. False without sound. */
  public async prepareAudioContext(preferredRate: number = APP_SAMPLE_RATE): Promise<boolean> {
    const targetRate = Number.isFinite(preferredRate) && preferredRate >= MIN_SAMPLE_RATE ? preferredRate : APP_SAMPLE_RATE;
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      try {
        this.audioCtx = openAudioContext({ sampleRate: targetRate, latencyHint: 'interactive' });
      } catch {
        try {
          this.audioCtx = openAudioContext({ latencyHint: 'interactive' });
        } catch {
          this.audioCtx = openAudioContext();
        }
      }
      if (!this.audioCtx) return false;
      this.workletReady = false;
      this.workletNode = null;
      await this.applySinkId();
    }
    await resumeAudioContext(this.audioCtx);
    if (!this.workletReady && this.audioCtx.audioWorklet && typeof this.audioCtx.audioWorklet.addModule === 'function') {
      try {
        if (!this.workletBlobUrl) {
          const blob = new Blob([BrowserAudioMonitorPlayer.WORKLET_CODE], { type: 'application/javascript' });
          this.workletBlobUrl = URL.createObjectURL(blob);
        }
        await this.audioCtx.audioWorklet.addModule(this.workletBlobUrl);
        this.workletNode = new AudioWorkletNode(this.audioCtx, BrowserAudioMonitorPlayer.WORKLET_NAME, {
          numberOfInputs: 0,
          numberOfOutputs: 1,
          outputChannelCount: [1],
          processorOptions: {
            streamSampleRate: this.streamSampleRate || targetRate,
            engineBufferSize: this.engineBufferSize,
          },
        });
        this.workletNode.connect(this.audioCtx.destination);
        this.workletReady = true;
      } catch {
        this.workletNode = null;
        this.workletReady = false;
      }
    }
    return true;
  }

  /** Stop reading the stream. */
  private abortStreamReader(): boolean {
    this.active = false;
    if (this.abortController) {
      try {
        this.abortController.abort();
      } catch {
        /* ignore */
      }
      this.abortController = null;
    }
    return true;
  }

  /** Play the stream from this address. */
  public async start(streamUrl: string = API_PATHS.monitorStream, onStreamEnded: StreamEndedHandler | null = null): Promise<boolean> {
    this.abortStreamReader();
    if (!(await this.prepareAudioContext(this.streamSampleRate))) throw new Error(NO_SOUND_TEXT);
    this.onStreamEnded = typeof onStreamEnded === 'function' ? onStreamEnded : null;
    this.nextPlayTime = (this.audioCtx?.currentTime ?? 0) + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    if (this.workletReady && this.workletNode) {
      this.workletNode.port.postMessage({ type: 'reset' });
    }
    this.abortController = new AbortController();
    this.active = true;
    void this.consumeStream(streamUrl, this.abortController.signal);
    return true;
  }

  /** The reason the app gives for refusing the stream, else the status of its answer. */
  private static async refusalReason(response: Response): Promise<string> {
    const fallback = `Monitor stream HTTP ${response.status}`;
    try {
      const answer = (await response.json()) as { message?: unknown } | null;
      return typeof answer?.message === 'string' && answer.message ? answer.message : fallback;
    } catch {
      return fallback;
    }
  }

  /** Read the stream and hand on its samples until it ends or is stopped. */
  private async consumeStream(streamUrl: string, signal: AbortSignal): Promise<boolean> {
    let leftover = new Uint8Array(0);
    let endedUnexpectedly = false;
    let endReason = 'Monitor audio stream closed';
    try {
      const response = await fetch(streamUrl, { signal, cache: 'no-store' });
      if (!response.ok || !response.body) {
        endReason = await BrowserAudioMonitorPlayer.refusalReason(response);
        endedUnexpectedly = this.active;
        this.active = false;
        if (endedUnexpectedly && this.onStreamEnded) this.onStreamEnded(endReason);
        return false;
      }
      const rawRate = parseInt(response.headers.get('X-Audio-Sample-Rate') || '', 10);
      if (Number.isFinite(rawRate) && rawRate >= MIN_SAMPLE_RATE && rawRate <= MAX_SAMPLE_RATE) {
        this.streamSampleRate = rawRate;
        if (this.workletReady && this.workletNode) {
          this.workletNode.port.postMessage({ type: 'rate', sampleRate: rawRate });
        }
      }
      const reader = response.body.getReader();
      while (this.active) {
        const { done, value } = await reader.read();
        if (done) {
          endedUnexpectedly = this.active;
          break;
        }
        if (!value || value.byteLength === 0) continue;
        let combined: Uint8Array;
        if (leftover.byteLength > 0) {
          combined = new Uint8Array(leftover.byteLength + value.byteLength);
          combined.set(leftover, 0);
          combined.set(value, leftover.byteLength);
        } else {
          combined = value;
        }
        const usableBytes = combined.byteLength - (combined.byteLength % BrowserAudioMonitorPlayer.BYTES_PER_SAMPLE);
        const remainderBytes = combined.byteLength - usableBytes;
        leftover = remainderBytes > 0 ? combined.slice(usableBytes) : new Uint8Array(0);
        if (usableBytes > 0) {
          const sliceBuf = combined.slice(0, usableBytes).buffer;
          this.scheduleChunk(new Float32Array(sliceBuf));
        }
      }
    } catch (err) {
      if (err instanceof Error && err.name === 'AbortError') {
        return true;
      }
      endedUnexpectedly = this.active;
      endReason = err instanceof Error && err.message ? err.message : endReason;
    }
    if (endedUnexpectedly) {
      this.active = false;
      if (this.onStreamEnded) this.onStreamEnded(endReason);
    }
    return true;
  }

  /** Play one block of samples, through the worklet or as a buffer of its own. */
  private scheduleChunk(floatSamples: Float32Array): boolean {
    if (!this.active || !this.audioCtx || floatSamples.length === 0) return false;
    if (this.workletReady && this.workletNode) {
      this.workletNode.port.postMessage(floatSamples, [floatSamples.buffer]);
      return true;
    }
    const sampleRate = this.streamSampleRate || APP_SAMPLE_RATE;
    const buf = this.audioCtx.createBuffer(1, floatSamples.length, sampleRate);
    buf.getChannelData(0).set(floatSamples);
    const src = this.audioCtx.createBufferSource();
    src.buffer = buf;
    src.connect(this.audioCtx.destination);
    const now = this.audioCtx.currentTime;
    const maxLagSec = Math.max(BrowserAudioMonitorPlayer.MAX_LAG_SEC, (this.engineBufferSize / sampleRate) * 3);
    if (this.nextPlayTime < now || this.nextPlayTime - now > maxLagSec) {
      this.nextPlayTime = now + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    }
    src.start(this.nextPlayTime);
    this.nextPlayTime += buf.duration;
    return true;
  }

  /** Stop playing and close the audio context. */
  public async stop(): Promise<boolean> {
    this.abortStreamReader();
    this.onStreamEnded = null;
    if (this.workletNode) {
      try {
        this.workletNode.port.postMessage({ type: 'reset' });
        this.workletNode.disconnect();
      } catch {
        /* ignore */
      }
      this.workletNode = null;
    }
    this.workletReady = false;
    if (this.workletBlobUrl) {
      try {
        URL.revokeObjectURL(this.workletBlobUrl);
      } catch {
        /* ignore */
      }
      this.workletBlobUrl = null;
    }
    if (this.audioCtx) {
      try {
        await this.audioCtx.close();
      } catch {
        /* ignore */
      }
      this.audioCtx = null;
    }
    this.nextPlayTime = 0;
    return true;
  }
}
