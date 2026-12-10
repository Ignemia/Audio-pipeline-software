// Server-Sent-Events telemetry client (Task 4-002): one EventSource per page, closed while the tab is
// hidden, with a hand-off to the 160 ms snapshot poll after repeated failures and a periodic retry.
export const TELEMETRY_STREAM_URL = '/api/telemetry/stream';
export const STREAM_ERROR_LIMIT = 3;
export const STREAM_RETRY_MS = 10000;
export const STREAM_EVENT_NAME = 'telemetry';

export interface TelemetryEnvelope {
  v: number;
  seq: number;
  t_ns: number;
  data: Record<string, unknown>;
  rta: unknown;
}

export type TelemetryPacketHandler = (packet: Record<string, unknown>) => void;

export class TelemetryStreamClient {
  private source: EventSource | null = null;
  private onPacket: TelemetryPacketHandler | null = null;
  private onFallback: (() => void) | null = null;
  private errors = 0;
  private connected = false;
  private running = false;
  private retryTimerId: number | null = null;
  private readonly onVisibility = (): void => {
    if (!this.running) return;
    if (document.hidden) this.closeSource();
    else if (this.source === null && this.retryTimerId === null) this.open();
  };

  public start(onPacket: TelemetryPacketHandler, onFallback: () => void): boolean {
    if (typeof EventSource === 'undefined') return false;
    this.stop();
    this.onPacket = onPacket;
    this.onFallback = onFallback;
    this.running = true;
    this.errors = 0;
    document.addEventListener('visibilitychange', this.onVisibility);
    if (!document.hidden) this.open();
    return true;
  }

  public stop(): boolean {
    this.running = false;
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.clearRetry();
    this.closeSource();
    return true;
  }

  public isConnected(): boolean {
    return this.connected;
  }

  public static parseEnvelope(raw: string): TelemetryEnvelope | null {
    try {
      const env = JSON.parse(raw) as Partial<TelemetryEnvelope>;
      if (typeof env !== 'object' || env === null || typeof env.data !== 'object' || env.data === null) return null;
      return env as TelemetryEnvelope;
    } catch {
      return null;
    }
  }

  private open(): boolean {
    this.closeSource();
    const source = new EventSource(TELEMETRY_STREAM_URL);
    this.source = source;
    source.addEventListener(STREAM_EVENT_NAME, (ev: Event) => {
      const env = TelemetryStreamClient.parseEnvelope((ev as MessageEvent<string>).data);
      if (env === null || this.onPacket === null) return;
      this.errors = 0;
      this.connected = true;
      this.onPacket(env.data);
    });
    source.onerror = () => {
      this.connected = false;
      this.errors += 1;
      // CLOSED means the server refused the stream (403/503): no browser retry, so fall back at once.
      if (source.readyState === EventSource.CLOSED || this.errors >= STREAM_ERROR_LIMIT) this.fallBack();
    };
    return true;
  }

  private fallBack(): boolean {
    this.closeSource();
    this.errors = 0;
    if (this.onFallback !== null) this.onFallback();
    this.clearRetry();
    this.retryTimerId = window.setTimeout(() => {
      this.retryTimerId = null;
      if (this.running && !document.hidden) this.open();
    }, STREAM_RETRY_MS);
    return true;
  }

  private closeSource(): boolean {
    if (this.source !== null) {
      this.source.close();
      this.source = null;
    }
    this.connected = false;
    return true;
  }

  private clearRetry(): boolean {
    if (this.retryTimerId !== null) window.clearTimeout(this.retryTimerId);
    this.retryTimerId = null;
    return true;
  }
}
