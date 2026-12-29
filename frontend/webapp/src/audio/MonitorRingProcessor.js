// @ts-check
// Plays the monitor stream from a ring buffer. This file runs in the browser's audio thread, which
// loads it as it stands: no imports, no TypeScript. monitorRingNode.ts sends its options.

const CAPACITY = 65536; // a power of two, so that a mask wraps the positions
const MASK = CAPACITY - 1;
const SAME_RATE_TOLERANCE = 1e-4;

/** Holds the samples that wait, and plays them at the rate of the sound device. */
class MonitorRingProcessor extends AudioWorkletProcessor {
  /** @param {{ processorOptions?: import('./monitorRingNode').RingOptions }} options what the page sends at the start */
  constructor(options) {
    super();
    const { streamSampleRate, engineBufferSize, limits } = /** @type {import('./monitorRingNode').RingOptions} */ (options.processorOptions);
    this.limits = limits;
    this.ring = new Float32Array(CAPACITY);
    this.writePos = 0;
    this.readPos = 0;
    this.isPrimed = false;
    this.lastOut = 0;
    this.fracPhase = 0;
    this.streamRate = streamSampleRate;
    this.targetQueued = 0;
    this.maxQueued = 0;
    this.setBlockSize(engineBufferSize);
    /** @param {MessageEvent} ev samples, or a change the page tells */
    this.port.onmessage = (ev) => this.receive(ev.data);
  }

  /**
   * Take samples or a change.
   * @param {any} msg
   */
  receive(msg) {
    if (msg instanceof Float32Array) this.push(msg);
    else if (msg?.type === 'rate' && Number.isFinite(msg.sampleRate)) this.streamRate = msg.sampleRate;
    else if (msg?.type === 'bufferSize' && msg.bufferSize > 0) this.setBlockSize(Math.round(msg.bufferSize));
    else if (msg?.type === 'reset') this.reset();
  }

  /**
   * How much sound waits before playing starts, and above which the oldest is dropped.
   * @param {number} block
   */
  setBlockSize(block) {
    const { minQueued, minMaxQueued, headroom } = this.limits;
    this.targetQueued = Math.max(minQueued, block);
    this.maxQueued = Math.min(CAPACITY - headroom, Math.max(minMaxQueued, block * 2 + headroom));
  }

  /** Forget all sound. */
  reset() {
    this.ring.fill(0);
    this.writePos = 0;
    this.readPos = 0;
    this.isPrimed = false;
    this.lastOut = 0;
    this.fracPhase = 0;
  }

  /**
   * Add samples; too much waiting sound is skipped, so that the delay does not grow.
   * @param {Float32Array} chunk
   */
  push(chunk) {
    const queued = this.writePos - this.readPos;
    if (queued + chunk.length >= CAPACITY) this.readPos = this.writePos - Math.min(this.targetQueued, queued);
    for (let i = 0; i < chunk.length; i++) this.ring[this.writePos++ & MASK] = chunk[i];
    if (this.writePos - this.readPos >= this.targetQueued) this.isPrimed = true;
    if (this.writePos - this.readPos > this.maxQueued) this.readPos = this.writePos - this.targetQueued;
  }

  /** One sample of the fade that follows the last sound, so that a gap does not click. */
  fade() {
    this.lastOut *= this.limits.starvedFade;
    return this.lastOut;
  }

  /** The next sample when stream and device have the same rate. */
  nextSame() {
    if (this.readPos >= this.writePos) {
      this.isPrimed = false;
      return this.fade();
    }
    this.lastOut = this.ring[this.readPos++ & MASK];
    return this.lastOut;
  }

  /**
   * The next sample at another device rate, between the two nearest of the stream.
   * @param {number} ratio samples of the stream for one of the device
   */
  nextBetween(ratio) {
    if (this.readPos + 1 >= this.writePos) {
      this.isPrimed = false;
      this.readPos = this.writePos;
      this.fracPhase = 0;
      return this.fade();
    }
    const before = this.ring[this.readPos & MASK];
    const after = this.ring[(this.readPos + 1) & MASK];
    this.lastOut = before + (after - before) * this.fracPhase;
    this.fracPhase += ratio;
    const whole = Math.floor(this.fracPhase);
    this.readPos += whole;
    this.fracPhase -= whole;
    return this.lastOut;
  }

  /**
   * Fill the next block of the speakers; true keeps the processor alive.
   * @param {Float32Array[][]} _inputs
   * @param {Float32Array[][]} outputs
   */
  process(_inputs, outputs) {
    const out = outputs[0]?.[0];
    if (!out) return true;
    if (this.isPrimed && this.writePos - this.readPos < 2) {
      this.isPrimed = false;
      this.readPos = this.writePos;
    }
    const ratio = this.streamRate / sampleRate;
    if (!this.isPrimed) for (let i = 0; i < out.length; i++) out[i] = this.fade();
    else if (Math.abs(ratio - 1) < SAME_RATE_TOLERANCE) for (let i = 0; i < out.length; i++) out[i] = this.nextSame();
    else for (let i = 0; i < out.length; i++) out[i] = this.nextBetween(ratio);
    return true;
  }
}

registerProcessor('monitor-ring-processor', MonitorRingProcessor);
