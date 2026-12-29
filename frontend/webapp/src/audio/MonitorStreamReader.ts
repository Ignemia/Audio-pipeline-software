// Reads one monitor stream of the app: float32 mono samples, split anywhere by the network.
import { MAX_SAMPLE_RATE, MIN_SAMPLE_RATE } from '../constants/audioConstants';

const BYTES_PER_SAMPLE = Float32Array.BYTES_PER_ELEMENT;
const CLOSED_TEXT = 'Monitor audio stream closed';

/** Who gets what the stream carries. */
export interface MonitorStreamHandlers {
  onRate: (sampleRate: number) => void;
  onSamples: (samples: Float32Array) => void;
  /** The stream ended without being stopped. */
  onEnded: (reason: string) => void;
}

/** The reason the app gives for refusing the stream, else the status of its answer. */
async function refusalReason(response: Response): Promise<string> {
  const fallback = `Monitor stream HTTP ${response.status}`;
  try {
    const answer = (await response.json()) as { message?: unknown } | null;
    return typeof answer?.message === 'string' && answer.message ? answer.message : fallback;
  } catch {
    return fallback;
  }
}

/** Reads one stream from its start to its end; a new start needs a new reader. */
export class MonitorStreamReader {
  private readonly handlers: MonitorStreamHandlers;
  private readonly abort = new AbortController();
  private leftover = new Uint8Array(0); // the first bytes of a sample whose rest is still on its way
  private isOpen = true;

  /** The handlers are called until the stream ends or is stopped. */
  public constructor(handlers: MonitorStreamHandlers) {
    this.handlers = handlers;
  }

  /** True until the stream ends or is stopped. */
  public isReading(): boolean {
    return this.isOpen;
  }

  /** Stop reading; nobody is told. */
  public stop(): void {
    this.isOpen = false;
    this.abort.abort();
  }

  /** Read the stream until it ends or is stopped. */
  public async read(url: string): Promise<void> {
    let reason: string;
    try {
      reason = await this.readAll(url);
    } catch (err) {
      reason = (err instanceof Error && err.message) || CLOSED_TEXT;
    }
    if (!this.isOpen) return;
    this.isOpen = false;
    this.handlers.onEnded(reason);
  }

  /** Hand on every sample; gives the reason of the end. */
  private async readAll(url: string): Promise<string> {
    const response = await fetch(url, { signal: this.abort.signal, cache: 'no-store' });
    if (!response.ok || !response.body) return refusalReason(response);
    const rate = parseInt(response.headers.get('X-Audio-Sample-Rate') || '', 10);
    if (this.isOpen && rate >= MIN_SAMPLE_RATE && rate <= MAX_SAMPLE_RATE) this.handlers.onRate(rate);
    const reader = response.body.getReader();
    while (this.isOpen) {
      const { done, value } = await reader.read();
      if (done) break;
      const samples = this.joinSamples(value);
      if (this.isOpen && samples.length > 0) this.handlers.onSamples(samples);
    }
    return CLOSED_TEXT;
  }

  /** The whole samples of the bytes so far; the rest waits for the next packet. */
  private joinSamples(packet: Uint8Array): Float32Array {
    const bytes = new Uint8Array(this.leftover.byteLength + packet.byteLength);
    bytes.set(this.leftover, 0);
    bytes.set(packet, this.leftover.byteLength);
    const usable = bytes.byteLength - (bytes.byteLength % BYTES_PER_SAMPLE);
    this.leftover = bytes.slice(usable);
    return new Float32Array(bytes.buffer.slice(0, usable));
  }
}
