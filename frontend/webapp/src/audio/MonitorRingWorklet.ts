export class BrowserAudioMonitorPlayer {
  public static readonly SAMPLE_RATE = 48000;
  public static readonly BYTES_PER_SAMPLE = 4;
  public static readonly WORKLET_NAME = 'monitor-ring-processor';
  public static readonly STREAM_URL = '/api/audio/monitor/stream';

  public static readonly WORKLET_CODE = `
class MonitorRingProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.cap = 16384;
    this.mask = this.cap - 1;
    this.ring = new Float32Array(this.cap);
    this.writePos = 0;
    this.readPos = 0;
    this.primed = false;
    this.primeSamples = 768;
    this.maxQueued = 3072;
    this.targetQueued = 1024;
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
      if (msg.type === 'reset') {
        this.ring.fill(0);
        this.writePos = 0;
        this.readPos = 0;
        this.primed = false;
        this.lastOut = 0.0;
        this.fracPhase = 0.0;
        return;
      }
      const chunk = msg instanceof Float32Array ? msg : (msg.samples instanceof Float32Array ? msg.samples : null);
      if (!chunk || chunk.length === 0) return;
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
        this.lastOut *= 0.92;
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
          this.lastOut *= 0.92;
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
        this.lastOut *= 0.92;
        out[i] = this.lastOut;
      }
    }
    return true;
  }
}
registerProcessor('monitor-ring-processor', MonitorRingProcessor);
`;

  private audioCtx: AudioContext | null = null;
  private gainNode: GainNode | null = null;
  private workletNode: AudioWorkletNode | null = null;
  private workletBlobUrl: string | null = null;
  private abortController: AbortController | null = null;
  private active = false;
  private streamSampleRate = BrowserAudioMonitorPlayer.SAMPLE_RATE;

  public isPlaying(): boolean {
    return this.active;
  }

  public async prepareAudioContext(preferredRate = BrowserAudioMonitorPlayer.SAMPLE_RATE): Promise<void> {
    const rate = Number.isFinite(preferredRate) && preferredRate >= 8000 ? preferredRate : 48000;
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      try {
        this.audioCtx = new Ctx({ sampleRate: rate, latencyHint: 'interactive' });
      } catch {
        this.audioCtx = new Ctx();
      }
      this.gainNode = this.audioCtx.createGain();
      this.gainNode.gain.value = 1.0;
      this.gainNode.connect(this.audioCtx.destination);
      this.workletNode = null;
    }
    if (this.audioCtx.state === 'suspended') {
      await this.audioCtx.resume();
    }
    if (!this.workletNode && this.audioCtx.audioWorklet) {
      if (!this.workletBlobUrl) {
        const blob = new Blob([BrowserAudioMonitorPlayer.WORKLET_CODE], { type: 'application/javascript' });
        this.workletBlobUrl = URL.createObjectURL(blob);
      }
      await this.audioCtx.audioWorklet.addModule(this.workletBlobUrl);
      this.workletNode = new AudioWorkletNode(this.audioCtx, BrowserAudioMonitorPlayer.WORKLET_NAME, {
        numberOfInputs: 0,
        numberOfOutputs: 1,
        outputChannelCount: [1],
        processorOptions: { streamSampleRate: this.streamSampleRate },
      });
      if (this.gainNode) this.workletNode.connect(this.gainNode);
    }
  }

  public async start(
    streamUrl = BrowserAudioMonitorPlayer.STREAM_URL,
    onEnded: ((reason: string) => void) | null = null
  ): Promise<void> {
    await this.stop();
    await this.prepareAudioContext();
    this.active = true;
    this.abortController = new AbortController();
    const signal = this.abortController.signal;
    void this.consumeStream(streamUrl, signal, onEnded);
  }

  private async consumeStream(
    url: string,
    signal: AbortSignal,
    onEnded: ((reason: string) => void) | null
  ): Promise<void> {
    try {
      const resp = await fetch(url, { signal, cache: 'no-store' });
      if (!resp.ok || !resp.body) {
        this.active = false;
        if (onEnded) onEnded('http_error');
        return;
      }
      const headerRate = Number(resp.headers.get('X-Audio-Sample-Rate'));
      if (Number.isFinite(headerRate) && headerRate >= 8000) {
        this.streamSampleRate = headerRate;
        this.workletNode?.port.postMessage({ type: 'rate', sampleRate: headerRate });
      }
      const reader = resp.body.getReader();
      let leftover = new Uint8Array(0);
      while (this.active && !signal.aborted) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!value || value.byteLength === 0) continue;
        const merged = new Uint8Array(leftover.byteLength + value.byteLength);
        merged.set(leftover, 0);
        merged.set(value, leftover.byteLength);
        const usableBytes = merged.byteLength - (merged.byteLength % 4);
        leftover = merged.slice(usableBytes);
        if (usableBytes > 0) {
          const samples = new Float32Array(merged.buffer, 0, usableBytes / 4);
          this.workletNode?.port.postMessage(new Float32Array(samples));
        }
      }
    } catch {
      if (!signal.aborted && onEnded) onEnded('stream_aborted');
    } finally {
      this.active = false;
    }
  }

  public async stop(): Promise<void> {
    this.active = false;
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
    this.workletNode?.port.postMessage({ type: 'reset' });
  }
}
